# Специфікація тегів документування програмного коду

**Проєкт:** Система каталогізації та швидкого пошуку дизайн-референсів (`web-app_for_design-references`)  
**Стандарт:** PEP 257 + Google-style Docstrings (обробка через `sphinx.ext.napoleon`) + SDD Traceability Tags + OpenAPI 3.0.3 Extensions  
**Мова:** Python 3.10+

---

## 1. Мета та інструменти генерації

Для автоматичної побудови API-довідника з вихідного коду в проєкті використовується **Sphinx** (`sphinx.ext.autodoc`, `sphinx.ext.napoleon`, `sphinx.ext.viewcode`), а для контролю повноти й формату docstring-ів — лінтер **Ruff** (група правил `D` у конвенції `google`).

Для REST-контракту (`spec/openapi.json` / `spec/openapi.yaml`) додатково використовуються стандартні OpenAPI-теги опису операцій і користувацький тег трасування `x-req-id`.

---

## 2. Таблиця тегів і секцій документування Python (Google Style / Sphinx Napoleon)

| Тег / секція | Призначення | Синтаксис у коді | Як рендериться Sphinx |
|---|---|---|---|
| **Module Docstring** | Загальне призначення модуля, роль в архітектурі та перелік трасованих вимог | `"""Domain models for ..."""` на початку файлу | Заголовок та вступ сторінки модуля в `autodoc` |
| **Summary Line** | Однорядковий імперативний опис сутності/методу (завершується крапкою, до 100 символів) | `"""Filters references by all given tags."""` | Короткий опис у списку членів класу/модуля |
| **`Args:`** | Опис вхідних параметрів функції або методу (ім'я, тип, обмеження, значення за замовчуванням) | `Args:\n    tags (Set[str]): Tag filters.` | Поля `:param:` / `:type:` у Sphinx |
| **`Attributes:`** | Опис полів класу / `@dataclass` (ім'я, тип, інваріанти) | `Attributes:\n    id (str): Unique ID.` | Поля `:ivar:` у описі класу |
| **`Returns:`** | Тип та семантика значення, яке повертається (включно з кортежами `(status, payload)`) | `Returns:\n    List[Reference]: Matching items.` | Секція `:returns:` / `:rtype:` |
| **`Raises:`** | Типи винятків (`ValidationError`, `ApiError`, `OSError`) та умови їх збудження | `Raises:\n    ApiError: On validation failure.` | Секція `:raises:` |
| **`Contract:` / `Note:`** | Неочевидні інваріанти: атомарність, потокобезпечність, ідемпотентність, санітизація XSS | `Note:\n    Thread-safe via RLock.` | Виділений блок приміток (`.. note::`) |
| **`Example:`** | Мінімальний відтворюваний приклад виклику (за потреби) | `Example:\n    >>> ref.has_facet("style")` | Форматований блок прикладу |
| **`Traceability:`** | SDD-прив'язка до ідентифікаторів SRS (`REQ-*`, `AC-*`), `ADD-001` та OpenAPI `operationId` | `Traceability:\n    REQ-F-005, AC-F-005.1` | Блок метаданих трасування у документації |

---

## 3. Спеціальні теги в REST API специфікації (`spec/openapi.yaml` / `.json`)

| Тег OpenAPI | Рівень застосування | Призначення |
|---|---|---|
| `operationId` | HTTP-операція | Канонічний ідентифікатор операції (`createReference`, `updateCollection`), що збігається з диспетчером `Service.dispatch` |
| `summary` / `description` | Операція, параметр, схема | Людиночитабельний опис ендпоінту, параметрів та обмежень |
| `x-req-id` | HTTP-операція | Розширення SDD для автоматичного зв'язування операції API з вимогами `REQ-F-*` / `REQ-NF-*` (16/16 операцій) |
| `tags` | Корінь + операція | Групування ендпоінтів за ресурсами: `References`, `Collections`, `Categories`, `System` |

---

## 4. Приклад еталонного docstring у проєкті

```python
def filter_by_tags(self, tags: Set[str]) -> List[Reference]:
    """Filters catalog references using conjunctive (AND) tag semantics.

    Normalizes every non-empty query tag (trim, lowercase, strip leading '#')
    and returns references containing the full normalized tag subset.

    Args:
        tags: Collection of raw tag or facet strings (for example,
            ``{"#Dark", "style:clean"}``). Empty or whitespace-only values are ignored.

    Returns:
        List of ``Reference`` instances matching all non-empty tags, or all
        catalog references when ``tags`` contains no valid tokens.

    Traceability:
        REQ-F-005, AC-F-005.1, AC-F-005.2, SCN-03, SCN-04.
    """
```

---

## 5. Правила якості коментарів та docstring-ів

1. **Без тавтології:** docstring не повинен механічно дублювати код (наприклад, *«Повертає список»* без пояснення умов вибірки чи сортування).
2. **Контракт передусім:** обов'язково фіксувати граничні умови (`limit` 1..100, довжина `title` <= 255, довжина `name` 1..100, допустимі схеми `http://` / `https://`), побічні ефекти (атомарний запис на диск, відкат copy-on-write) та формат помилок.
3. **Синхронізація з кодом:** відповідність параметрів у `Args:` фактичним сигнатурам перевіряється автоматичним скриптом `scripts/verify_lab6_docs.py`.

