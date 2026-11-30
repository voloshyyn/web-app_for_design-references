"""Automated audit of the Requirements Traceability Matrix (spec/traceability-matrix.md)."""
import ast
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def extract_test_functions() -> dict[str, set[str]]:
    """Return mapping {test_filename: {test_function_names}} via AST parsing."""
    mapping: dict[str, set[str]] = {}
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        mapping[path.name] = {
            node.name
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        }
    return mapping


def extract_src_symbols() -> dict[str, set[str]]:
    """Return mapping {module_filename: {symbol_names}} via AST parsing."""
    mapping: dict[str, set[str]] = {}
    for path in sorted((ROOT / "src").glob("*.py")):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        syms: set[str] = set()
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                syms.add(node.name)
                if isinstance(node, ast.ClassDef):
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            syms.add(f"{node.name}.{item.name}")
                            syms.add(item.name)
        mapping[path.name] = syms
    return mapping


def parse_rtm_rows(rtm_text: str) -> list[dict]:
    """Parse Markdown table rows from the main RTM table in spec/traceability-matrix.md."""
    rows = []
    in_table = False
    headers: list[str] = []
    for line in rtm_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("| ID вимоги"):
            in_table = True
            headers = [h.strip() for h in stripped.strip("|").split("|")]
            continue
        if in_table:
            if not stripped.startswith("|"):
                break
            if set(stripped.replace("|", "").replace("-", "").strip()) == set():
                continue
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if len(cells) == len(headers):
                rows.append(dict(zip(headers, cells)))
    return rows


def main() -> int:
    """Run automated RTM audit and write JSON + Markdown reports."""
    srs_text = (ROOT / "spec/srs.md").read_text(encoding="utf-8")
    add_text = (ROOT / "spec/addendum-001-collection-rename.md").read_text(encoding="utf-8")
    rtm_text = (ROOT / "spec/traceability-matrix.md").read_text(encoding="utf-8")
    openapi = json.loads((ROOT / "spec/openapi.json").read_text(encoding="utf-8"))

    expected_reqs = sorted(set(re.findall(r"REQ-(?:F|NF)-\d{3}", srs_text + "\n" + add_text)))
    expected_acs = sorted(set(re.findall(r"AC-(?:F|NF)-\d{3}\.\d+", srs_text + "\n" + add_text)))

    rows = parse_rtm_rows(rtm_text)
    empty_cells = []
    for row in rows:
        for col, val in row.items():
            if not val or val in {"-", "TODO", "TBD"}:
                empty_cells.append({"req": row.get("ID вимоги", "?"), "column": col})

    row_ids = [row["ID вимоги"].strip("`") for row in rows]
    rtm_reqs = set(row_ids)
    invalid_ac_links = []
    missing_tickets = []
    backlog = (ROOT / "docs/sdd-backlog.md").read_text(encoding="utf-8")
    tickets = set(re.findall(r"^\|\s*`([A-Z][A-Z0-9-]+)`\s*\|", backlog, re.M))
    tickets.update(path.stem for path in (ROOT / "docs/tickets").glob("*.md"))
    rtm_acs = set()
    for row, req in zip(rows, row_ids):
        linked = set(re.findall(r"AC-(?:F|NF)-\d{3}\.\d+", row["Критерій прийняття (AC)"]))
        expected = {ac for ac in expected_acs if ac.rsplit(".", 1)[0] == req.replace("REQ-", "AC-")}
        if linked != expected:
            invalid_ac_links.append(req)
        rtm_acs.update(linked)
        ticket_ids = re.findall(r"`([^`]+)`", row["Тікет"])
        ticket_ids = [ticket for ticket in ticket_ids if not ticket.endswith(".md")]
        missing_tickets.extend(f"{req}: {ticket}" for ticket in set(ticket_ids) - tickets)
        if not ticket_ids:
            missing_tickets.append(req)
    missing_reqs = sorted(set(expected_reqs) - rtm_reqs)
    missing_acs = sorted(set(expected_acs) - rtm_acs)
    unknown_reqs = sorted(rtm_reqs - set(expected_reqs))

    test_funcs = extract_test_functions()
    src_syms = extract_src_symbols()
    openapi_ops = {
        op["operationId"]
        for path_item in openapi["paths"].values()
        for m, op in path_item.items()
        if m in {"get", "post", "put", "delete"}
    }

    missing_test_refs = []
    referenced_tests: set[tuple[str, str]] = set()
    for match in re.finditer(r"(test_[a-zA-Z0-9_]+\.py)::([a-zA-Z0-9_]+)", rtm_text):
        t_file, t_func = match.group(1), match.group(2)
        referenced_tests.add((t_file, t_func))
        if t_file not in test_funcs or t_func not in test_funcs[t_file]:
            missing_test_refs.append(f"{t_file}::{t_func}")

    all_tests = {(f, fn) for f, fns in test_funcs.items() for fn in fns}
    unmapped_tests = sorted(f"{f}::{fn}" for (f, fn) in (all_tests - referenced_tests))

    missing_code_refs = []
    for match in re.finditer(r"src/([a-zA-Z0-9_]+\.py)::([A-Za-z0-9_.]+)", rtm_text):
        s_file, s_sym = match.group(1), match.group(2)
        if s_file not in src_syms or s_sym not in src_syms[s_file]:
            missing_code_refs.append(f"src/{s_file}::{s_sym}")

    missing_doc_files = []
    for match in re.finditer(r"(?:docs|spec|README\.md)[A-Za-z0-9_./-]*\.md", rtm_text):
        rel = match.group(0)
        if not (ROOT / rel).exists():
            missing_doc_files.append(rel)

    interface_refs = " ".join(row["Елемент інтерфейсу (API / межа UI)"] for row in rows)
    missing_ops_in_rtm = sorted(op for op in openapi_ops if f"`{op}`" not in interface_refs)

    passed = (
        len(rows) == len(expected_reqs)
        and not invalid_ac_links
        and not missing_tickets
        and not empty_cells
        and not missing_reqs
        and not missing_acs
        and not unknown_reqs
        and not missing_test_refs
        and not missing_code_refs
        and not missing_doc_files
        and not unmapped_tests
        and not missing_ops_in_rtm
    )

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if passed else "FAIL",
        "rtm_rows_count": len(rows),
        "expected_requirements": expected_reqs,
        "expected_acceptance_criteria_count": len(expected_acs),
        "empty_cells": empty_cells,
        "missing_requirements": missing_reqs,
        "missing_acceptance_criteria": missing_acs,
        "invalid_ac_links": invalid_ac_links,
        "missing_tickets": sorted(missing_tickets),
        "unknown_requirements": unknown_reqs,
        "missing_test_references": missing_test_refs,
        "unmapped_tests": unmapped_tests,
        "missing_code_references": missing_code_refs,
        "missing_doc_files": missing_doc_files,
        "missing_openapi_operations_in_rtm": missing_ops_in_rtm,
    }

    (ROOT / "logs/lab6-rtm-audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    md_lines = [
        "# Автоматичний аудит матриці простежуваності (RTM) — ЛР6",
        "",
        f"- **Статус:** `{report['status']}`",
        f"- **Дата:** {report['timestamp']}",
        f"- **Рядків у таблиці RTM:** {len(rows)}",
        f"- **Очікувано вимог (`REQ-*`):** {len(expected_reqs)} (відсутніх: {len(missing_reqs)}, невідомих: {len(unknown_reqs)})",
        f"- **Очікувано AC (`AC-*`):** {len(expected_acs)} (відсутніх: {len(missing_acs)})",
        f"- **Порожніх комірок:** {len(empty_cells)}",
        f"- **Неіснуючих посилань на тести:** {len(missing_test_refs)}",
        f"- **Тестів без прив'язки в RTM:** {len(unmapped_tests)}",
        f"- **Неіснуючих посилань на код (`src/`):** {len(missing_code_refs)}",
        f"- **Неіснуючих файлів документації:** {len(missing_doc_files)}",
        f"- **Операцій OpenAPI поза RTM:** {len(missing_ops_in_rtm)}",
        "",
    ]
    for label, items in [
        ("Порожні комірки", empty_cells),
        ("Відсутні REQ", missing_reqs),
        ("Відсутні AC", missing_acs),
        ("Невідповідні зв’язки REQ → AC", invalid_ac_links),
        ("Відсутні тікети", sorted(missing_tickets)),
        ("Невідомі REQ", unknown_reqs),
        ("Неіснуючі тести", missing_test_refs),
        ("Тести без вимог", unmapped_tests),
        ("Неіснуючий код", missing_code_refs),
        ("Відсутні документи", missing_doc_files),
        ("Операції OpenAPI поза RTM", missing_ops_in_rtm),
    ]:
        if items:
            md_lines.append(f"## {label}")
            for it in items:
                md_lines.append(f"- `{it}`")
            md_lines.append("")

    (ROOT / "logs/lab6-rtm-audit.md").write_text("\n".join(md_lines), encoding="utf-8")
    print(
        f"RTM audit: {report['status']} | rows={len(rows)} | "
        f"missing_req={len(missing_reqs)} | unmapped_tests={len(unmapped_tests)}"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

