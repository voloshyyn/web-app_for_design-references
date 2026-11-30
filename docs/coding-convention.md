# Coding Convention — Каталог дизайн-референсів (`web-app_for_design-references`)

**Версія:** 1.0  
**Дата затвердження:** 2026-11-30  
**Основний стандарт:** [PEP 8 — Style Guide for Python Code](https://peps.python.org/pep-0008/)  
**Стандарт документування:** [PEP 257 — Docstring Conventions](https://peps.python.org/pep-0257/) та [Google Python Style Guide (Docstrings)](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings)  
**Автоматичний контроль:** `ruff` (правила `E`, `W`, `F`, `I`, `N`, `D`, `B`, конфігурація у [`pyproject.toml`](../pyproject.toml))

---

## 1. Призначення та межі дії

Ця конвенція визначає єдині правила оформлення вихідного коду, іменування та технічного документування в проєкті `web-app_for_design-references`. Вона обов'язкова для всіх модулів у `src/` та скриптів автоматизації у `scripts/`, щоб:

- забезпечити детермінований та передбачуваний стиль коду між ітераціями людини й ШІ-кодингового агента;
- виключити стилістичний дрейф і неоднозначні імена, узгодивши код із глосарієм предметної області [`spec/glossary.md`](../spec/glossary.md);
- уможливити автоматичну генерацію API-документації інструментом **Sphinx** (`autodoc` + `napoleon`).

---

## 2. Форматування та структура коду (PEP 8)

1. **Відступи:** 4 пробіли на рівень; символи табуляції заборонені.
2. **Довжина рядка:** максимум 100 символів (практичне розширення PEP 8 для читабельних URL, контрактних повідомлень і типізації).
3. **Кодування та переноси:** UTF-8 без BOM, завершення рядків `LF` (`\n`).
4. **Лапки:** подвійні лапки `"` для рядкових літералів і потрійні подвійні `"""` для docstring-ів.
5. **Імпорти:** групування за PEP 8 у три секції (стандартна бібліотека -> сторонні бібліотеки -> модулі проєкту `src.*`), відсортовані лексикографічно (перевіряється правилом `I` у `ruff`). Невикористані імпорти заборонені (`F401`).
6. **Порожні рядки:** два порожні рядки перед визначеннями класів і функцій верхнього рівня; один порожній рядок між методами класу.

---

## 3. Іменування та відповідність глосарію (Ubiquitous Language)

Імена сутностей і ключових методів повинні відповідати [`spec/glossary.md`](../spec/glossary.md) та OpenAPI-контракту [`spec/openapi.json`](../spec/openapi.json):

| Категорія | Правило PEP 8 | Канонічні імена проєкту |
|---|---|---|
| Модулі | `snake_case` | `models.py`, `repository.py`, `service.py`, `audit.py`, `api.py` |
| Класи / винятки | `CapWords` (`PascalCase`) | `Reference`, `Collection`, `Catalog`, `Repository`, `Audit`, `Service`, `Application`, `ValidationError`, `ApiError` |
| Функції та методи | `snake_case` | `filter_by_tags`, `search`, `remove_category`, `add_reference`, `remove_reference`, `validate_reference`, `reference_dto` |
| Константи | `UPPER_SNAKE_CASE` | `ROOT`, `DEFAULT_CATEGORY`, `MAX_REQUEST_BODY_BYTES`, `SAFE_URL_SCHEMES` |
| Публічні HTTP `operationId` | `camelCase` (за OpenAPI 3.0.3) | `listReferences`, `createReference`, `updateCollection`, `deleteCategory` тощо |

> **Правило незмінності контракту:** Публічні OpenAPI `operationId`, назви JSON-полів DTO (`title`, `url`, `image_url`, `category`, `tags`, `notes`, `reference_ids`) та публічні сигнатури з SRS 6.2 не перейменовуються без нового адендуму.

---

## 4. Правила написання Docstrings (PEP 257 + Google Style)

Кожен модуль, клас, публічна функція та метод повинні мати структурований docstring, який фіксує контракт, а не механічно переказує очевидний код:

1. **Перший рядок:** стислий імперативний підсумок, завершений крапкою.
2. **Обов'язкові секції (де застосовно):**
   - `Args:` — опис кожного параметра, типу та допустимих значень/обмежень;
   - `Returns:` — точний опис значення, що повертається, або HTTP-кортежу `(status, payload)`;
   - `Raises:` — перелік винятків (`ValidationError`, `ApiError`, `ValueError`, `OSError`) та умов їх виникнення;
   - `Contract:` / `Note:` — інваріанти (атомарність, ідемпотентність, потокобезпечність, санітизація);
   - `Traceability:` — посилання на ідентифікатори SRS/адендуму (`REQ-F-*`, `REQ-NF-*`, `AC-*`, `ADD-001`, `operationId`).

Детальний довідник тегів наведено в [`docs/docstring-tags-spec.md`](docstring-tags-spec.md).

