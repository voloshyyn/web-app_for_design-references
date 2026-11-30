"""Automated audit of code identifiers against the domain glossary and OpenAPI contract."""
import ast
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"

CANONICAL_ENTITIES = {
    "Reference": ("src/models.py", "Class"),
    "Collection": ("src/models.py", "Class"),
    "Catalog": ("src/models.py", "Class"),
    "ValidationError": ("src/models.py", "Exception"),
    "Repository": ("src/repository.py", "Class"),
    "Audit": ("src/audit.py", "Class"),
    "Service": ("src/service.py", "Class"),
    "ApiError": ("src/service.py", "Exception"),
    "Application": ("src/api.py", "Class"),
}

CANONICAL_METHODS = {
    "src/models.py": [
        "Reference.validate",
        "Reference.add_tag",
        "Reference.remove_tag",
        "Reference.matches_tag",
        "Reference.has_facet",
        "Collection.add_reference",
        "Collection.remove_reference",
        "Catalog.add_reference",
        "Catalog.remove_reference",
        "Catalog.filter_by_tags",
        "Catalog.search",
        "Catalog.remove_category",
    ],
    "src/repository.py": ["reference_dto", "Repository.load", "Repository.save"],
    "src/audit.py": ["timestamp", "Audit.write"],
    "src/service.py": [
        "validate_reference",
        "collection_name",
        "Service.collection",
        "Service.execute",
        "Service.dispatch",
    ],
    "src/api.py": ["problem", "create_app", "main"],
}

DOMAIN_TERMS = {
    "Reference", "Category", "Collection", "Tag", "Facet Tag", "Note",
    "Conjunctive Filtering (AND)", "Full-Text Search", "Search Space",
    "URL Sanitization", "Fallback Reassignment",
}


def collect_symbols(py_path: Path) -> set[str]:
    """Extract top-level and class-scoped symbol names from a Python file."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    symbols: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.add(node.name)
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        symbols.add(f"{node.name}.{item.name}")
    return symbols


def extract_service_operations(service_path: Path) -> set[str]:
    """Extract OpenAPI operationId string literals handled by src/service.py."""
    source = service_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(service_path))
    ops: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if re.fullmatch(r"[a-z]+[A-Z][A-Za-z]+", node.value):
                ops.add(node.value)
    return ops


def main() -> int:
    """Run glossary and OpenAPI identifier audit and export evidence reports."""
    glossary_text = (ROOT / "spec/glossary.md").read_text(encoding="utf-8")
    glossary_terms = set(re.findall(r"^\|[^|]+\|\s*`([^`]+)`\s*\|", glossary_text, re.M))
    missing_terms = sorted(DOMAIN_TERMS - glossary_terms)
    openapi = json.loads((ROOT / "spec/openapi.json").read_text(encoding="utf-8"))

    file_symbols = {
        f"src/{p.name}": collect_symbols(p)
        for p in sorted(SRC_DIR.glob("*.py"))
        if p.name != "__init__.py"
    }

    entity_checks = []
    for name, (rel_path, kind) in CANONICAL_ENTITIES.items():
        present = name in file_symbols.get(rel_path, set())
        in_glossary = name in glossary_terms if name in DOMAIN_TERMS else None
        entity_checks.append(
            {
                "symbol": name,
                "kind": kind,
                "module": rel_path,
                "present_in_code": present,
                "glossary_aligned": in_glossary,
            }
        )

    method_checks = []
    for rel_path, expected in CANONICAL_METHODS.items():
        present_set = file_symbols.get(rel_path, set())
        for sym in expected:
            method_checks.append(
                {
                    "symbol": sym,
                    "module": rel_path,
                    "present_in_code": sym in present_set,
                }
            )

    openapi_ops = {
        op["operationId"]
        for path_item in openapi["paths"].values()
        for method, op in path_item.items()
        if method in {"get", "post", "put", "delete"}
    }
    service_ops = extract_service_operations(ROOT / "src/service.py")
    missing_ops = sorted(openapi_ops - service_ops)
    extra_ops = sorted(service_ops - openapi_ops)

    passed = (
        not missing_terms
        and all(c["present_in_code"] for c in entity_checks)
        and all(c["present_in_code"] for c in method_checks)
        and not missing_ops
    )

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if passed else "FAIL",
        "glossary_terms_extracted": sorted(glossary_terms),
        "missing_glossary_terms": missing_terms,
        "entities_checked": entity_checks,
        "methods_checked": method_checks,
        "openapi_operations_count": len(openapi_ops),
        "service_operations_matched": sorted(openapi_ops & service_ops),
        "missing_operations": missing_ops,
        "extra_camel_case_tokens": extra_ops,
    }

    (ROOT / "logs/lab6-glossary-check.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# Аудит відповідності коду глосарію та OpenAPI — ЛР6",
        "",
        f"- **Статус:** `{report['status']}`",
        f"- **Дата:** {report['timestamp']}",
        f"- **Термінів у `spec/glossary.md`:** {len(glossary_terms)}",
        f"- **Відсутні терміни:** {', '.join(missing_terms) or '—'}",
        f"- **Операцій OpenAPI у `src/service.py`:** "
        f"{len(report['service_operations_matched'])}/{len(openapi_ops)}",
        "",
        "## Перевірка канонічних сутностей та класів",
        "",
        "| Символ | Тип | Модуль | Статус |",
        "|---|---|---|---|",
    ]
    for item in entity_checks:
        st = "PASS" if item["present_in_code"] else "FAIL"
        lines.append(f"| `{item['symbol']}` | {item['kind']} | `{item['module']}` | {st} |")

    lines.extend(
        [
            "",
            "## Перевірка методів та функцій",
            "",
            "| Символ | Модуль | Статус |",
            "|---|---|---|",
        ]
    )
    for item in method_checks:
        st = "PASS" if item["present_in_code"] else "FAIL"
        lines.append(f"| `{item['symbol']}` | `{item['module']}` | {st} |")

    if missing_ops:
        lines.extend(["", f"**Відсутні operationId:** {', '.join(missing_ops)}"])

    (ROOT / "logs/lab6-glossary-check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Glossary audit: {report['status']} ({len(report['service_operations_matched'])}/{len(openapi_ops)} operations)")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

