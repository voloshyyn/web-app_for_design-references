# Каталог дизайн-референсів (`web-app_for_design-references`)

Локальний REST API на **Python 3.10+** для збереження, категоризації, фасетного тегування, пошуку та організації дизайн-референсів у тематичні колекції. Серверне виконання побудоване виключно на стандартній бібліотеці Python без зовнішніх залежностей, зовнішніх СУБД чи хмарних сервісів.

---

## 1. Залежності та вимоги до середовища

- **Runtime:** Python 3.10+ (перевірено на Python 3.13.13; сервер використовує лише стандартну бібліотеку).
- **Тестування та звітність ЛР5 (`requirements-dev.txt`):** `pytest==9.2.0`, `jsonschema==4.26.0`, `PyYAML==6.0.3`, `coverage==7.17.3`, `openapi-spec-validator==0.9.0`, `reportlab==4.4.9`.
- **Лінтинг та автодокументація ЛР6 (`requirements-lab6.txt`):** `ruff==0.17.6`, `sphinx==9.2.0`.

---

## 2. Встановлення та розгортання

Клонуйте репозиторій та перейдіть у каталог проєкту:

```powershell
git clone https://github.com/voloshyyn/web-app_for_design-references.git
cd web-app_for_design-references
```

### Варіант А — Через готові PowerShell-оркестратори (рекомендовано на Windows)

Скрипти `lab5.ps1` та `lab6.ps1` автоматично знаходять Python 3.10+ та за потреби встановлюють залежності в локальні каталоги `.lab5-deps/` і `.lab6-deps/`:

```powershell
.\lab5.ps1 test      # тести, coverage (>=95% моделей), контрактні перевірки та HTTP-валідація
.\lab6.ps1 all       # повний конвеєр ЛР6: lint -> glossary -> Sphinx/OpenAPI docs -> tests -> verify-docs -> audit-rtm -> report -> package
```

Якщо локальна політика PowerShell блокує запуск скриптів:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\lab6.ps1 all
```

### Варіант Б — Портативне встановлення через `pip`

```powershell
python -m pip install -r requirements-dev.txt -r requirements-lab6.txt
python -X utf8 scripts/check_lab5.py
```

---

## 3. Запуск та конфігурація сервера

Запуск локального HTTP-сервера (порт за замовчуванням `8000`, адреса `127.0.0.1`):

```powershell
.\lab5.ps1 serve             # http://127.0.0.1:8000/api/v1
.\lab5.ps1 serve -Port 8001  # запуск на іншому порту
python -X utf8 -m src.api --port 8000
```

Перевірка працездатності (`GET /api/v1/health`):

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
```

Зупинка сервера: `Ctrl+C` (записує подію `shutdown` у журнал аудиту).

### Основні файли даних та конфігурації

- `pyproject.toml`: конфігурація `ruff` (PEP 8 + Google-style Docstrings, `line-length = 100`).
- `spec/openapi.json` / `spec/openapi.yaml`: актуальний контракт API `1.1.0` (16 операцій, включно з `ADD-001`).
- `spec/openapi-baseline.json`: базова версія `1.0.0` (15 операцій).
- `data/catalog.json`: локальне сховище стану каталогу; кожна мутація записується атомарно.
- `logs/runtime/api.jsonl`: структурований журнал подій (`startup`, `request`, `error`, `shutdown`) без збереження тіл запитів, параметрів запиту чи нотаток.

### Резервне копіювання, експорт та імпорт

1. **Експорт / бекап:** зупиніть сервер (`Ctrl+C`) та скопіюйте `data/catalog.json`.
2. **Імпорт:** зупиніть сервер, збережіть поточний `data/catalog.json` як резервну копію, замініть його сумісним JSON-файлом та запустіть сервер знову. Пошкоджений JSON не перезаписується порожнім каталогом — сервер завершить старт із помилкою.
3. Одночасно запускайте лише один процес сервера на один файл `data/catalog.json`.

---

## 4. Команди тестування, лінтингу та документування

| Команда | Призначення |
|---|---|
| `.\lab5.ps1 test` | Повний прогін `pytest`, покриття `src/models.py` >= 95%, OpenAPI та HTTP-валідація |
| `.\lab5.ps1 audit` | Контроль чутливості (fault injection для `REQ-F-001..009`) + повна регресія |
| `.\lab5.ps1 demo` | Автоматизований HTTP-сценарій на тимчасових даних (самостійно завершує сервер) |
| `.\lab6.ps1 lint` | Перевірка відповідності коду `src/` конвенції PEP 8 / PEP 257 (`ruff`) |
| `.\lab6.ps1 glossary` | Перевірка узгодженості імен у `src/` з [`spec/glossary.md`](spec/glossary.md) та OpenAPI |
| `.\lab6.ps1 docs` | Генерація [`docs/api-reference.md`](docs/api-reference.md) з OpenAPI та Sphinx HTML з docstring-ів |
| `.\lab6.ps1 verify-docs` | Перевірка README, API-документації (проти коду) та посібника користувача (проти HTTP API) |
| `.\lab6.ps1 audit-rtm` | Автоматичний аудит матриці простежуваності [`spec/traceability-matrix.md`](spec/traceability-matrix.md) |
| `.\lab6.ps1 report` | Генерація протоколу ЛР6 (`docs/lab6-report.md`, PDF, DOCX) |

---

## 5. Архітектура та документація

Система побудована за принципом розділення відповідальності:

```text
src/api.py (HTTP/WSGI + OpenAPI routes + RFC 7807 + JSON HTML escaping)
  └── src/service.py (бізнес-операції + DTO валідація + copy-on-write транзакції)
        ├── src/models.py (Reference, Collection, Catalog, теги, фасети, пошук)
        └── src/repository.py (атомарне збереження JSON: temp + fsync + os.replace)
src/audit.py (потокобезпечний JSONL-аудит)
```

- **Coding Convention:** [`docs/coding-convention.md`](docs/coding-convention.md)
- **Теги документування коду:** [`docs/docstring-tags-spec.md`](docs/docstring-tags-spec.md)
- **REST API-довідник (OpenAPI 1.1.0):** [`docs/api-reference.md`](docs/api-reference.md)
- **Посібник користувача:** [`docs/user-guide.md`](docs/user-guide.md)
- **Матриця простежуваності (RTM):** [`spec/traceability-matrix.md`](spec/traceability-matrix.md)
- **Фінальний підсумок та FINAL-GATE:** [`logs/lab6-final-summary.md`](logs/lab6-final-summary.md), [`logs/lab6-final-gate.md`](logs/lab6-final-gate.md)

---

## 6. Межі системи

Це навчальний локальний серверний REST API, а не багатокористувацький хмарний сервіс. Вебінтерфейс браузера (візуальна картка `REQ-F-007` і критерій ергономіки «до 3 кліків» `REQ-NF-002`) не входить до серверної реалізації та явно зафіксований у матриці простежуваності як межа обсягу поточного релізу.
