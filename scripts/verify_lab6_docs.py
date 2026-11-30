"""Automated verification of README, API documentation (Python + OpenAPI), and User Guide."""
from base64 import b64encode
from datetime import datetime, timezone
import importlib
import inspect
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from wsgiref.simple_server import WSGIRequestHandler, make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import generate_api_docs
from src.api import create_app


def powershell_examples(markdown: str) -> list[str]:
    """Read PowerShell blocks containing HTTP requests from the documentation."""
    return [
        block for block in re.findall(r"```powershell\n(.*?)\n```", markdown, re.S)
        if "Invoke-RestMethod" in block
    ]


def run_example(command: str, port: int) -> object:
    """Run the documented command against the isolated server and read its result."""
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        raise RuntimeError("PowerShell is required to verify the documented examples.")
    command = command.replace("127.0.0.1:8000", f"127.0.0.1:{port}")
    script = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8\n"
        "$ErrorActionPreference = 'Stop'\n"
        "$result = & {\n" + command + "\n}\n"
        "ConvertTo-Json -InputObject $result -Depth 10 -Compress"
    )
    encoded = b64encode(script.encode("utf-16-le")).decode("ascii")
    result = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"PowerShell exit {result.returncode}")
    return json.loads(result.stdout)


class QuietHandler(WSGIRequestHandler):
    """Suppress stderr HTTP access logs during automated verification."""

    def log_message(self, format: str, *args: object) -> None:
        return None


def parse_docstring_args(doc: str | None) -> list[str]:
    """Extract parameter names listed under an Args: section in a Google-style docstring."""
    if not doc:
        return []
    lines = doc.splitlines()
    in_args = False
    args_indent = None
    found: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped == "Args:":
            in_args = True
            args_indent = len(line) - len(line.lstrip())
            continue
        if in_args:
            if not stripped:
                continue
            indent = len(line) - len(line.lstrip())
            if indent <= (args_indent or 0) and stripped.endswith(":"):
                break
            match = re.match(r"^\s*\*{0,2}([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:\([^)]*\))?\s*:", line)
            if match:
                # Only capture parameter-level indentation (first nested level)
                if indent <= (args_indent or 0) + 6:
                    found.append(match.group(1))
    return found


def verify_readme() -> dict:
    """Execute README commands and server startup in an isolated environment."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    required_keywords = ["pytest", "src.api", "catalog.json", "api.jsonl", "lab6.ps1"]
    sections_ok = all(k in readme for k in required_keywords)

    checks = []
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (ROOT / ".lab5-deps", ROOT))), PYTHONUTF8="1")

    # 1. CLI help verification
    cli_proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "src.api", "--help"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    checks.append(
        {
            "check": "python -m src.api --help",
            "passed": cli_proc.returncode == 0 and "--port" in cli_proc.stdout,
            "detail": cli_proc.stdout.strip().splitlines()[0] if cli_proc.stdout else cli_proc.stderr,
        }
    )

    # 2. Smoke tests in clean subprocess with documented env
    smoke_proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "pytest", "tests/test_smoke.py", "-q", "-p", "no:cacheprovider"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    checks.append(
        {
            "check": "pytest tests/test_smoke.py -q",
            "passed": smoke_proc.returncode == 0,
            "detail": (smoke_proc.stdout + smoke_proc.stderr).strip(),
        }
    )

    # 3. Clean temporary server startup + /health check
    with TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        server = make_server(
            "127.0.0.1",
            0,
            create_app(tmp / "catalog.json", tmp / "audit.jsonl"),
            handler_class=QuietHandler,
        )
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            examples = powershell_examples(readme)
            try:
                actual = run_example(examples[0], server.server_port) if len(examples) == 1 else {}
                valid = actual.get("status") == "healthy"
            except (AttributeError, RuntimeError, ValueError, subprocess.TimeoutExpired):
                valid = False
            checks.append({"check": "README PowerShell health example", "passed": valid, "detail": ""})
            with urlopen(f"http://127.0.0.1:{server.server_port}/api/v1/health") as resp:
                health = json.loads(resp.read().decode("utf-8"))
                checks.append(
                    {
                        "check": "GET /api/v1/health on clean store",
                        "passed": resp.status == 200 and health.get("status") == "healthy",
                        "detail": health,
                    }
                )
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    passed = sections_ok and all(c["passed"] for c in checks)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if passed else "FAIL",
        "readme_sections_ok": sections_ok,
        "checks": checks,
    }


def verify_api_docs() -> dict:
    """Verify Python docstrings/signatures and REST docs match actual code and OpenAPI."""
    modules = ["src.models", "src.repository", "src.audit", "src.service", "src.api"]
    modules_rst = (ROOT / "docs/sphinx/modules.rst").read_text(encoding="utf-8")
    api_ref_md = (ROOT / "docs/api-reference.md").read_text(encoding="utf-8")
    openapi = json.loads((ROOT / "spec/openapi.json").read_text(encoding="utf-8"))

    symbol_results = []
    for mod_name in modules:
        mod = importlib.import_module(mod_name)
        in_sphinx = f".. automodule:: {mod_name}" in modules_rst
        symbol_results.append(
            {
                "symbol": mod_name,
                "kind": "module",
                "has_docstring": bool(inspect.getdoc(mod)),
                "documented_in_sphinx": in_sphinx,
                "args_match": True,
            }
        )
        for name, obj in inspect.getmembers(mod):
            if name.startswith("_"):
                continue
            if getattr(obj, "__module__", None) != mod_name:
                continue
            if inspect.isclass(obj):
                symbol_results.append(
                    {
                        "symbol": f"{mod_name}.{name}",
                        "kind": "class",
                        "has_docstring": bool(inspect.getdoc(obj)),
                        "documented_in_sphinx": in_sphinx,
                        "args_match": True,
                    }
                )
                for m_name, m_obj in inspect.getmembers(obj, predicate=inspect.isfunction):
                    if m_name.startswith("_") and m_name != "__call__":
                        continue
                    sig = inspect.signature(m_obj)
                    sig_params = [p for p in sig.parameters if p not in {"self", "cls"}]
                    doc = inspect.getdoc(m_obj)
                    doc_args = parse_docstring_args(doc)
                    args_ok = (not sig_params) or (doc_args == sig_params)
                    symbol_results.append(
                        {
                            "symbol": f"{mod_name}.{name}.{m_name}",
                            "kind": "method",
                            "has_docstring": bool(doc),
                            "documented_in_sphinx": in_sphinx,
                            "signature_params": sig_params,
                            "docstring_args": doc_args,
                            "args_match": args_ok,
                        }
                    )
            elif inspect.isfunction(obj):
                sig = inspect.signature(obj)
                sig_params = list(sig.parameters.keys())
                doc = inspect.getdoc(obj)
                doc_args = parse_docstring_args(doc)
                args_ok = (not sig_params) or (doc_args == sig_params)
                symbol_results.append(
                    {
                        "symbol": f"{mod_name}.{name}",
                        "kind": "function",
                        "has_docstring": bool(doc),
                        "documented_in_sphinx": in_sphinx,
                        "signature_params": sig_params,
                        "docstring_args": doc_args,
                        "args_match": args_ok,
                    }
                )

    rest_checks = []
    for path, methods in openapi["paths"].items():
        for method in ("get", "post", "put", "delete"):
            if method not in methods:
                continue
            op_id = methods[method]["operationId"]
            present = (f"`{op_id}`" in api_ref_md) and (f"{method.upper()} {path}" in api_ref_md)
            rest_checks.append({"operationId": op_id, "endpoint": f"{method.upper()} {path}", "present": present})

    schema_checks = [
        {"schema": name, "present": f"### `{name}`" in api_ref_md}
        for name in openapi["components"]["schemas"]
    ]

    reference_current = generate_api_docs.main(check=True) == 0
    passed = (
        reference_current
        and all(s["has_docstring"] and s["documented_in_sphinx"] and s["args_match"] for s in symbol_results)
        and all(r["present"] for r in rest_checks)
        and all(s["present"] for s in schema_checks)
    )
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if passed else "FAIL",
        "reference_matches_openapi": reference_current,
        "python_symbols_checked": len(symbol_results),
        "python_symbols": symbol_results,
        "rest_operations_checked": len(rest_checks),
        "rest_operations": rest_checks,
        "schemas_checked": len(schema_checks),
        "schemas": schema_checks,
    }


def verify_user_guide() -> dict:
    """Execute core User Guide scenarios against a live temporary HTTP server."""
    guide_text = (ROOT / "docs/user-guide.md").read_text(encoding="utf-8")
    required_terms = [
        "Reference",
        "Category",
        "Collection",
        "General",
        "style:",
        "/api/v1/references",
        "/api/v1/collections",
        "/api/v1/categories",
    ]
    terminology_ok = all(term in guide_text for term in required_terms)
    examples = powershell_examples(guide_text)

    steps = []
    with TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        server = make_server(
            "127.0.0.1",
            0,
            create_app(tmp / "catalog.json", tmp / "audit.jsonl"),
            handler_class=QuietHandler,
        )
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def call(method: str, path: str, body: dict | None = None, expected: int = 200):
            data = json.dumps(body).encode("utf-8") if body is not None else None
            req = Request(
                f"http://127.0.0.1:{server.server_port}/api/v1{path}",
                data=data,
                method=method,
                headers={"Content-Type": "application/json"},
            )
            try:
                resp = urlopen(req)
            except HTTPError as err:
                resp = err
            with resp:
                raw = resp.read()
                assert resp.status == expected, (method, path, resp.status, raw)
                return json.loads(raw) if raw else None

        try:
            if len(examples) != 5:
                raise ValueError(f"Expected five HTTP examples, found {len(examples)}")
            health = run_example(examples[0], server.server_port)
            steps.append({"step": "Guide health command", "passed": health["status"] == "healthy"})
            # 1. Create custom category (SCN-01/05 setup)
            cat = run_example(examples[1], server.server_port)
            steps.append({"step": "Create category Editorial", "passed": cat["name"] == "Editorial"})

            # 2. Create reference with normalized tags and facet tag (SCN-01)
            ref = run_example(examples[2], server.server_port)
            steps.append(
                {
                    "step": "Create reference with normalized + facet tags",
                    "passed": sorted(ref["tags"]) == ["minimalism", "style:swiss"],
                }
            )

            # 3. Reject unsafe URL (SCN-02)
            err = call(
                "POST",
                "/references",
                {"title": "XSS", "url": "javascript:alert(1)"},
                422,
            )
            steps.append({"step": "Reject unsafe javascript: URL", "passed": err["code"] == "UNSAFE_URL_PROTOCOL"})

            # 4. Conjunctive filter + search (SCN-03/04/06)
            found = run_example(examples[3], server.server_port)
            steps.append(
                {
                    "step": "AND tag filter + full-text search",
                    "passed": found["total"] == 1 and found["items"][0]["id"] == ref["id"],
                }
            )

            # 5. Collection N:M & ADD-001 rename (SCN-07/08)
            col = call("POST", "/collections", {"name": "Q4 Concept", "description": "Grid study"}, 201)
            call("POST", f"/collections/{col['id']}/references/{ref['id']}", expected=200)
            rename_example = examples[4].replace("<id>", col["id"])
            renamed = run_example(rename_example, server.server_port)
            steps.append(
                {
                    "step": "Link reference and rename collection (ADD-001)",
                    "passed": renamed["name"] == "Q4 Approved" and renamed["reference_ids"] == [ref["id"]],
                }
            )

            # 6. Category deletion fallback to General (SCN-05)
            mig = call("DELETE", "/categories/Editorial")
            card = call("GET", f"/references/{ref['id']}")
            steps.append(
                {
                    "step": "Category deletion fallback to General",
                    "passed": mig["affected_references_count"] == 1 and card["category"] == "General",
                }
            )
        except (AssertionError, KeyError, RuntimeError, TypeError, ValueError, subprocess.TimeoutExpired) as error:
            steps.append({"step": "Documented scenario", "passed": False, "detail": str(error)})
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    passed = terminology_ok and all(s["passed"] for s in steps)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if passed else "FAIL",
        "terminology_ok": terminology_ok,
        "steps": steps,
    }


def write_markdown_reports(readme_res: dict, api_res: dict, guide_res: dict) -> None:
    """Write human-readable Markdown summaries for each verification check."""
    (ROOT / "logs/lab6-readme-verification.md").write_text(
        "\n".join(
            [
                "# Перевірка README в ізольованому середовищі — ЛР6",
                "",
                f"- **Статус:** `{readme_res['status']}`",
                f"- **Наявність обов'язкових розділів:** {readme_res['readme_sections_ok']}",
                "",
                "| Перевірка | Статус | Деталі |",
                "|---|---|---|",
                *[
                    f"| `{c['check']}` | {'PASS' if c['passed'] else 'FAIL'} | `{c['detail']}` |"
                    for c in readme_res["checks"]
                ],
                "",
            ]
        ),
        encoding="utf-8",
    )

    bad_syms = [
        s for s in api_res["python_symbols"]
        if not (s["has_docstring"] and s["documented_in_sphinx"] and s["args_match"])
    ]
    (ROOT / "logs/lab6-api-doc-check.md").write_text(
        "\n".join(
            [
                "# Перевірка API-документації проти коду та OpenAPI — ЛР6",
                "",
                f"- **Статус:** `{api_res['status']}`",
                f"- **Перевірено символів Python (`src/`):** {api_res['python_symbols_checked']}",
                f"- **Невідповідностей у docstring/сигнатурах:** {len(bad_syms)}",
                f"- **Перевірено REST-операцій OpenAPI:** {sum(r['present'] for r in api_res['rest_operations'])}/{api_res['rest_operations_checked']}",
                f"- **Перевірено DTO-схем:** {sum(s['present'] for s in api_res['schemas'])}/{api_res['schemas_checked']}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (ROOT / "logs/lab6-user-guide-check.md").write_text(
        "\n".join(
            [
                "# Перевірка документації користувача проти фактичної системи — ЛР6",
                "",
                f"- **Статус:** `{guide_res['status']}`",
                f"- **Узгодженість термінології:** {guide_res['terminology_ok']}",
                "",
                "| Крок сценарію | Статус |",
                "|---|---|",
                *[f"| {s['step']} | {'PASS' if s['passed'] else 'FAIL'} |" for s in guide_res["steps"]],
                *[f"\n{s['detail']}" for s in guide_res["steps"] if "detail" in s],
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> int:
    """Run all Lab 6 documentation verification checks and write logs."""
    readme_res = verify_readme()
    api_res = verify_api_docs()
    guide_res = verify_user_guide()

    (ROOT / "logs/lab6-readme-verification.json").write_text(
        json.dumps(readme_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (ROOT / "logs/lab6-api-doc-check.json").write_text(
        json.dumps(api_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (ROOT / "logs/lab6-user-guide-check.json").write_text(
        json.dumps(guide_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_markdown_reports(readme_res, api_res, guide_res)

    overall = all(x["status"] == "PASS" for x in (readme_res, api_res, guide_res))
    print(
        f"Docs verification: README={readme_res['status']}, "
        f"API={api_res['status']}, UserGuide={guide_res['status']}"
    )
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
