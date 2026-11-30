"""Generate the Lab 6 verification summary, Markdown report, and form upload PDFs."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import importlib
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, Preformatted, SimpleDocTemplate

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)


class _SphinxTextExtractor(HTMLParser):
    """Extract clean readable text blocks from Sphinx singlehtml output."""

    def __init__(self) -> None:
        super().__init__()
        self.skip_depth = 0
        self.in_main = False
        self.blocks: list[str] = []
        self.current: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_dict = dict(attrs)
        if tag in {"script", "style", "nav"}:
            self.skip_depth += 1
            return
        if attr_dict.get("role") == "main" or attr_dict.get("class") == "body":
            self.in_main = True
        if self.in_main and not self.skip_depth and tag in {"h1", "h2", "h3", "h4", "p", "li", "dt", "dd"}:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "nav"} and self.skip_depth > 0:
            self.skip_depth -= 1
            return
        if self.in_main and not self.skip_depth and tag in {"h1", "h2", "h3", "h4", "p", "li", "dt", "dd"}:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self.in_main and not self.skip_depth:
            self.current.append(data)

    def _flush(self) -> None:
        text = " ".join("".join(self.current).split())
        if text and text != "¶":
            self.blocks.append(text.replace("¶", "").strip())
        self.current = []


def read_json(rel_path: str) -> object:
    """Load JSON file relative to repository root or return empty dict if missing."""
    path = ROOT / rel_path
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def register_cyrillic_font() -> str:
    """Register Arial or DejaVuSans TrueType font for Cyrillic PDF rendering."""
    font_candidates = [
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/arial.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    font_path = next((p for p in font_candidates if p.exists()), None)
    if font_path is None:
        raise RuntimeError("Arial or DejaVu Sans TrueType font is required.")
    if "LabFont" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("LabFont", str(font_path)))
    return "LabFont"


def render_pdf(title: str, footer_label: str, sections: list[tuple[str, str]], out_path: Path) -> None:
    """Render structured sections into an A4 PDF with Cyrillic font support."""
    font_name = register_cyrillic_font()
    heading = ParagraphStyle(
        "Heading",
        fontName=font_name,
        fontSize=15,
        leading=20,
        spaceAfter=12,
        textColor=colors.HexColor("#17334d"),
    )
    body_style = ParagraphStyle(
        "Body",
        fontName=font_name,
        fontSize=9.5,
        leading=13.5,
        spaceAfter=7,
    )
    code_style = ParagraphStyle(
        "Code",
        fontName=font_name,
        fontSize=8,
        leading=11,
        leftIndent=10,
        spaceAfter=8,
        textColor=colors.HexColor("#1f2937"),
    )

    story = []
    for idx, (sec_title, body) in enumerate(sections):
        if idx:
            story.append(PageBreak())
        story.append(Paragraph(escape(sec_title), heading))
        for block in body.split("\n\n"):
            cleaned = block.strip()
            if not cleaned:
                continue
            if cleaned.startswith("```"):
                lines = [ln for ln in cleaned.splitlines() if not ln.startswith("```")]
                story.append(Preformatted("\n".join(lines), code_style))
            else:
                story.append(Paragraph(escape(cleaned).replace("\n", "<br/>"), body_style))

    out_path.parent.mkdir(parents=True, exist_ok=True)

    def draw_footer(canvas, doc) -> None:
        canvas.setFont(font_name, 8)
        canvas.drawString(42, 24, footer_label)
        canvas.drawRightString(A4[0] - 42, 24, str(doc.page))

    SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=42,
        leftMargin=42,
        topMargin=42,
        bottomMargin=44,
        title=title,
        author="Андрій Волошин",
    ).build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)


def build_sphinx_pdf() -> Path:
    """Convert generated Sphinx singlehtml + module summaries into a single uploadable PDF."""
    singlehtml_path = ROOT / "output/autodoc/lab6-autodoc-sphinx.html"
    parser = _SphinxTextExtractor()
    parser.feed(singlehtml_path.read_text(encoding="utf-8"))

    # Group Sphinx extracted lines into manageable pages per module
    chunks: list[tuple[str, str]] = [
        ("Sphinx Autodoc — Design Reference Catalog v1.1.0", "\n\n".join(parser.blocks[:25]))
    ]
    remainder = parser.blocks[25:]
    step = 35
    for idx in range(0, len(remainder), step):
        part = remainder[idx : idx + step]
        chunks.append((f"Sphinx API Reference (розділ {idx // step + 1})", "\n\n".join(part)))

    out_path = ROOT / "output/pdf/lab6-autodoc-sphinx.pdf"
    render_pdf(
        "Sphinx Autodoc — Design Reference Catalog",
        "ЛР6 | Sphinx Autodoc | Андрій Волошин | КН-31",
        chunks,
        out_path,
    )
    return out_path


def build_docstring_tags_pdf() -> Path:
    """Render docs/docstring-tags-spec.md as an uploadable PDF."""
    text = (ROOT / "docs/docstring-tags-spec.md").read_text(encoding="utf-8")
    out_path = ROOT / "output/pdf/lab6-docstring-tags.pdf"
    render_pdf(
        "Опис тегів документування програмного коду — ЛР6",
        "ЛР6 | Теги документування коду | Андрій Волошин | КН-31",
        [("Специфікація тегів документування коду", text)],
        out_path,
    )
    return out_path


def build_verification_summary() -> dict:
    """Aggregate all Lab 5/6 checks into logs/lab6-verification.json."""
    lint_before = read_json("logs/lab6-lint-before.json")
    lint_after = read_json("logs/lab6-lint-after.json")
    glossary = read_json("logs/lab6-glossary-check.json")
    readme_v = read_json("logs/lab6-readme-verification.json")
    api_v = read_json("logs/lab6-api-doc-check.json")
    guide_v = read_json("logs/lab6-user-guide-check.json")
    rtm_v = read_json("logs/lab6-rtm-audit.json")
    lab5_v = read_json("logs/lab5-verification.json")
    faults = read_json("logs/lab5-fault-detection.json")

    before_count = len(lint_before) if isinstance(lint_before, list) else 0
    after_count = len(lint_after) if isinstance(lint_after, list) else -1

    all_passed = (
        after_count == 0
        and glossary.get("status") == "PASS"
        and readme_v.get("status") == "PASS"
        and api_v.get("status") == "PASS"
        and guide_v.get("status") == "PASS"
        and rtm_v.get("status") == "PASS"
        and lab5_v.get("automated_status") == "PASS"
        and lab5_v.get("model_coverage_percent", 0) >= 95
        and faults.get("status") == "PASS"
    )

    human_validation = (ROOT / "docs/lab6-human-validation.md").read_text(encoding="utf-8")
    human_approved = "рішення `FINAL-GATE`:** **GO**" in human_validation
    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if all_passed else "FAIL",
        "final_gate": "GO" if all_passed and human_approved else "REVISE",
        "lint_before_count": before_count,
        "lint_after_count": after_count,
        "glossary_status": glossary.get("status"),
        "readme_verification_status": readme_v.get("status"),
        "api_doc_check_status": api_v.get("status"),
        "user_guide_check_status": guide_v.get("status"),
        "rtm_audit_status": rtm_v.get("status"),
        "tests_status": lab5_v.get("automated_status"),
        "model_coverage_percent": lab5_v.get("model_coverage_percent"),
        "fault_detection_status": faults.get("status"),
    }
    (ROOT / "logs/lab6-verification.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> int:
    """Build Lab 6 verification evidence, Markdown/PDF reports, and form upload files."""
    summary = build_verification_summary()
    test_summary = (ROOT / "logs/lab5-final-tests.txt").read_text(encoding="utf-8").strip()
    coverage = read_json("logs/lab5-coverage.json")
    rtm_audit = read_json("logs/lab6-rtm-audit.json")
    api_check = read_json("logs/lab6-api-doc-check.json")
    readme_check = read_json("logs/lab6-readme-verification.json")
    guide_check = read_json("logs/lab6-user-guide-check.json")
    glossary_check = read_json("logs/lab6-glossary-check.json")
    form_answers = (ROOT / "docs/lab6-form-answers.md").read_text(encoding="utf-8")
    human_val = (ROOT / "docs/lab6-human-validation.md").read_text(encoding="utf-8")
    rtm_text = (ROOT / "spec/traceability-matrix.md").read_text(encoding="utf-8")
    history = subprocess.run(
        ["git", "log", "--format=%h %s", "-10"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()

    sections = [
        (
            "Лабораторна робота №6 — Протокол виконання",
            f"""Дисципліна: Проектування інформаційних систем
Тема: Завершення SDD-циклу, конвенція коду, документування, аудит RTM та фінальна валідація
Студент: Андрій Волошин, КН-31
Дата: 2026-11-30
Рішення FINAL-GATE: {summary['final_gate']}
Загальний статус верифікації: {summary['status']}

Мета роботи: привести код до узгодженої конвенції оформлення, сформувати технічну та користувацьку документацію, перевірити її відповідність фактичній системі, завершити матрицю простежуваності та провести фінальну валідацію відносно початкового задуму.""",
        ),
        (
            "1. Обрана Coding Convention та результати аналізу коду",
            f"""Обраний стандарт: PEP 8 (https://peps.python.org/pep-0008/) + PEP 257 / Google-style Docstrings (конфігурація ruff у pyproject.toml, регламент у docs/coding-convention.md).

Первинний аудит Ruff (до виправлень, logs/lab6-lint-before.txt): виявлено {summary['lint_before_count']} порушень (відсутні docstring-и, невідсортовані імпорти, невикористаний імпорт re, довгі рядки > 100, неланцюгові raise у except, зайвий вираз parsed.port).

Виконані дії:
- усі модулі src/models.py, src/repository.py, src/audit.py, src/service.py, src/api.py приведено до PEP 8 без зміни зовнішньої поведінки;
- додано повні Google-style docstring-и для кожного модуля, класу та публічного методу/функції (Args, Attributes, Returns, Raises, Contract, Traceability);
- повторний аудит Ruff (logs/lab6-lint-after.txt): {summary['lint_after_count']} помилок;
- аудит відповідності глосарію (scripts/check_glossary.py): {glossary_check.get('status')} ({len(glossary_check.get('service_operations_matched', []))}/{glossary_check.get('openapi_operations_count', 0)} операцій OpenAPI).""",
        ),
        (
            "2. Структура згенерованої документації та результати її перевірки",
            f"""Сформовані артефакти документації:
1. Специфікація тегів документування: docs/docstring-tags-spec.md та output/pdf/lab6-docstring-tags.pdf
2. Автодокументація Python-модулів (Sphinx 9.2.0, autodoc + napoleon + viewcode): output/autodoc/html/, output/autodoc/lab6-autodoc-sphinx.html, output/pdf/lab6-autodoc-sphinx.pdf
3. REST API-довідник (синхронізований зі spec/openapi.json v1.1.0, 16 операцій, 14 DTO): docs/api-reference.md
4. Інструкція з розгортання та запуску: README.md
5. Посібник користувача (сценарії SCN-01..SCN-08 включно з ADD-001): docs/user-guide.md

Результати автоматизованої перевірки (scripts/verify_lab6_docs.py):
- Перевірка README у контрольованому середовищі: {readme_check.get('status')} (CLI --help, smoke-тести, запуск сервера й команда /health з README)
- Перевірка API-документації проти коду та OpenAPI: {api_check.get('status')} (перевірено {api_check.get('python_symbols_checked')} Python-символів, {api_check.get('rest_operations_checked')} REST-операцій, {api_check.get('schemas_checked')} схем)
- Перевірка посібника користувача проти живого HTTP API: {guide_check.get('status')} ({len(guide_check.get('steps', []))} перевірок, зокрема виконання прикладів PowerShell із посібника)""",
        ),
        (
            "3. Завершена матриця простежуваності та автоматичний аудит RTM",
            f"""Результати аудиту scripts/audit_traceability.py (logs/lab6-rtm-audit.json):
- Статус: {rtm_audit.get('status')}
- Рядків вимог у RTM: {rtm_audit.get('rtm_rows_count')} (очікувано {len(rtm_audit.get('expected_requirements', []))})
- Критеріїв прийняття (AC): {rtm_audit.get('expected_acceptance_criteria_count')} (відсутніх: {len(rtm_audit.get('missing_acceptance_criteria', []))})
- Порожніх комірок: {len(rtm_audit.get('empty_cells', []))}
- Неіснуючих тестів: {len(rtm_audit.get('missing_test_references', []))}
- Тестів без вимог: {len(rtm_audit.get('unmapped_tests', []))}
- Неіснуючих посилань на код/документи: {len(rtm_audit.get('missing_code_references', [])) + len(rtm_audit.get('missing_doc_files', []))}

{rtm_text}""",
        ),
        (
            "4. Фінальна верифікація, валідація та рішення FINAL-GATE",
            f"""Результати тестів (.\\lab5.ps1 test / audit):
{test_summary}
Покриття моделей (src/models.py): {summary['model_coverage_percent']:.2f}% (поріг >= 95%)
Загальне покриття src: {coverage.get('totals', {}).get('percent_covered', 0):.2f}%
Контроль вимкнення операцій: {summary['fault_detection_status']} (9/9 перевірок)

{human_val}

Рішення FINAL-GATE: {summary['final_gate']} (logs/lab6-final-gate.md).
Історія комітів:
{history}""",
        ),
        ("5. Відповіді на питання Google Форми та висновки", form_answers),
    ]

    md_path = ROOT / "docs/lab6-report.md"
    md_path.write_text(
        "\n\n---\n\n".join(f"# {title}\n\n{body.rstrip()}" for title, body in sections) + "\n",
        encoding="utf-8",
    )

    report_pdf = ROOT / "output/pdf/lab6-report.pdf"
    render_pdf(
        "Лабораторна робота №6 — Протокол",
        "ЛР6 | Завершення SDD-циклу | Андрій Волошин | КН-31",
        sections,
        report_pdf,
    )
    tags_pdf = build_docstring_tags_pdf()
    sphinx_pdf = build_sphinx_pdf()

    print(f"Generated: {md_path}")
    print(f"Generated: {report_pdf}")
    print(f"Generated: {tags_pdf}")
    print(f"Generated: {sphinx_pdf}")
    print(f"Lab 6 verification: {summary['status']} | FINAL-GATE: {summary['final_gate']}")
    return 0 if summary["final_gate"] == "GO" else 1


if __name__ == "__main__":
    sys.exit(main())

