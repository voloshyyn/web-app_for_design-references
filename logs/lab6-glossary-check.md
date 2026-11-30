# Аудит відповідності коду глосарію та OpenAPI — ЛР6

- **Статус:** `PASS`
- **Дата:** 2026-11-30T20:49:42.624264+00:00
- **Термінів у `spec/glossary.md`:** 11
- **Відсутні терміни:** —
- **Операцій OpenAPI у `src/service.py`:** 16/16

## Перевірка канонічних сутностей та класів

| Символ | Тип | Модуль | Статус |
|---|---|---|---|
| `Reference` | Class | `src/models.py` | PASS |
| `Collection` | Class | `src/models.py` | PASS |
| `Catalog` | Class | `src/models.py` | PASS |
| `ValidationError` | Exception | `src/models.py` | PASS |
| `Repository` | Class | `src/repository.py` | PASS |
| `Audit` | Class | `src/audit.py` | PASS |
| `Service` | Class | `src/service.py` | PASS |
| `ApiError` | Exception | `src/service.py` | PASS |
| `Application` | Class | `src/api.py` | PASS |

## Перевірка методів та функцій

| Символ | Модуль | Статус |
|---|---|---|
| `Reference.validate` | `src/models.py` | PASS |
| `Reference.add_tag` | `src/models.py` | PASS |
| `Reference.remove_tag` | `src/models.py` | PASS |
| `Reference.matches_tag` | `src/models.py` | PASS |
| `Reference.has_facet` | `src/models.py` | PASS |
| `Collection.add_reference` | `src/models.py` | PASS |
| `Collection.remove_reference` | `src/models.py` | PASS |
| `Catalog.add_reference` | `src/models.py` | PASS |
| `Catalog.remove_reference` | `src/models.py` | PASS |
| `Catalog.filter_by_tags` | `src/models.py` | PASS |
| `Catalog.search` | `src/models.py` | PASS |
| `Catalog.remove_category` | `src/models.py` | PASS |
| `reference_dto` | `src/repository.py` | PASS |
| `Repository.load` | `src/repository.py` | PASS |
| `Repository.save` | `src/repository.py` | PASS |
| `timestamp` | `src/audit.py` | PASS |
| `Audit.write` | `src/audit.py` | PASS |
| `validate_reference` | `src/service.py` | PASS |
| `collection_name` | `src/service.py` | PASS |
| `Service.collection` | `src/service.py` | PASS |
| `Service.execute` | `src/service.py` | PASS |
| `Service.dispatch` | `src/service.py` | PASS |
| `problem` | `src/api.py` | PASS |
| `create_app` | `src/api.py` | PASS |
| `main` | `src/api.py` | PASS |
