"""Generate docs/api-reference.md directly from spec/openapi.json (v1.1.0)."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def schema_summary(schema: dict, components: dict) -> str:
    """Return a concise readable type or reference name for an OpenAPI schema."""
    if not schema:
        return "—"
    if "$ref" in schema:
        return f"`{schema['$ref'].split('/')[-1]}`"
    schema_type = schema.get("type", "object")
    if schema_type == "array":
        items = schema.get("items", {})
        return f"array[{schema_summary(items, components)}]"
    if schema.get("nullable"):
        return f"{schema_type} | null"
    return schema_type


def main(check: bool = False) -> int:
    """Generate Markdown REST API reference synchronized with spec/openapi.json."""
    spec = json.loads((ROOT / "spec/openapi.json").read_text(encoding="utf-8"))
    info = spec["info"]
    components = spec.get("components", {})
    schemas = components.get("schemas", {})

    lines = [
        f"# REST API Довідник — {info['title']} (v{info['version']})",
        "",
        "Цей довідник згенеровано автоматично зі специфікації [`spec/openapi.json`](../spec/openapi.json) "
        f"(OpenAPI {spec['openapi']}, актуальна версія `{info['version']}` з урахуванням `ADD-001`).",
        "",
        f"- **Базовий URL:** `{spec['servers'][0]['url']}`",
        "- **Формат даних:** `application/json; charset=utf-8`",
        "- **Формат помилок:** `application/problem+json` (RFC 7807)",
        "",
        "---",
        "",
        "## 1. Зведена таблиця операцій",
        "",
        "| № | Метод | Шлях | `operationId` | Вимоги (`x-req-id`) | Короткий опис |",
        "|---|---|---|---|---|---|",
    ]

    op_index = 0
    detailed_sections = []
    for path, methods in spec["paths"].items():
        for method in ("get", "post", "put", "delete"):
            if method not in methods:
                continue
            op_index += 1
            op = methods[method]
            op_id = op["operationId"]
            req_ids = ", ".join(op.get("x-req-id", [])) or "—"
            summary = op.get("summary", "").strip()
            lines.append(
                f"| {op_index} | `{method.upper()}` | `{path}` | `{op_id}` | `{req_ids}` | {summary} |"
            )

            sec = [
                f"### `{method.upper()} {path}` — `{op_id}`",
                "",
                f"- **Опис:** {op.get('description', summary).strip()}",
                f"- **Теги:** {', '.join(op.get('tags', [])) or '—'}",
                f"- **Трасування SRS:** `{req_ids}`",
            ]
            params = op.get("parameters", [])
            if params:
                sec.extend(["", "**Параметри:**", "", "| Ім'я | Розташування | Тип | Обов'язковий | Опис |", "|---|---|---|---|---|"])
                for p in params:
                    p_type = schema_summary(p.get("schema", {}), components)
                    p_req = "Так" if p.get("required") else "Ні"
                    p_desc = p.get("description", "").replace("\n", " ").strip()
                    sec.append(f"| `{p['name']}` | `{p['in']}` | {p_type} | {p_req} | {p_desc} |")

            if "requestBody" in op:
                rb_content = op["requestBody"].get("content", {})
                rb_schema = rb_content.get("application/json", {}).get("schema", {})
                sec.extend(["", f"**Тіло запиту (`application/json`):** {schema_summary(rb_schema, components)}"])

            sec.extend(["", "**Відповіді:**", ""])
            for code, resp in op["responses"].items():
                if "$ref" in resp:
                    resp_name = resp["$ref"].split("/")[-1]
                    resp_obj = components.get("responses", {}).get(resp_name, {})
                    r_desc = resp_obj.get("description", resp_name)
                    sec.append(f"- `{code}`: {r_desc} (`ProblemDetails`)")
                else:
                    r_desc = resp.get("description", "")
                    content = resp.get("content", {})
                    if "application/json" in content:
                        s_ref = schema_summary(content["application/json"].get("schema", {}), components)
                        sec.append(f"- `{code}`: {r_desc} ({s_ref})")
                    else:
                        sec.append(f"- `{code}`: {r_desc}")
            sec.append("")
            detailed_sections.extend(sec)

    lines.extend(["", "---", "", "## 2. Детальний опис операцій", ""] + detailed_sections)

    lines.extend(["---", "", "## 3. Схеми даних (DTO)", ""])
    for name, schema in schemas.items():
        lines.append(f"### `{name}`")
        props = schema.get("properties", {})
        required = set(schema.get("required", []))
        if props:
            lines.extend(["", "| Поле | Тип | Обов'язкове | Опис / обмеження |", "|---|---|---|---|"])
            for field_name, prop in props.items():
                f_type = schema_summary(prop, components)
                f_req = "Так" if field_name in required else "Ні"
                constraints = []
                if "minLength" in prop:
                    constraints.append(f"minLength={prop['minLength']}")
                if "maxLength" in prop:
                    constraints.append(f"maxLength={prop['maxLength']}")
                if "pattern" in prop:
                    constraints.append(f"pattern=`{prop['pattern']}`")
                if "default" in prop:
                    constraints.append(f"default=`{prop['default']}`")
                desc = prop.get("description", "").replace("\n", " ").strip()
                if constraints:
                    desc = f"{desc} ({', '.join(constraints)})".strip()
                lines.append(f"| `{field_name}` | {f_type} | {f_req} | {desc or '—'} |")
        lines.append("")

    out_path = ROOT / "docs/api-reference.md"
    content = "\n".join(lines).rstrip() + "\n"
    if check:
        return 0 if out_path.read_text(encoding="utf-8") == content else 1
    out_path.write_text(content, encoding="utf-8")
    print(f"Generated {out_path} with {op_index} operations and {len(schemas)} schemas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

