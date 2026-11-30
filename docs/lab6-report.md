# Лабораторна робота №6 — Протокол виконання

Дисципліна: Проектування інформаційних систем
Тема: Завершення SDD-циклу, конвенція коду, документування, аудит RTM та фінальна валідація
Студент: Андрій Волошин, КН-31
Дата: 2026-11-30
Рішення FINAL-GATE: GO
Загальний статус верифікації: PASS

Мета роботи: привести код до узгодженої конвенції оформлення, сформувати технічну та користувацьку документацію, перевірити її відповідність фактичній системі, завершити матрицю простежуваності та провести фінальну валідацію відносно початкового задуму.

---

# 1. Обрана Coding Convention та результати аналізу коду

Обраний стандарт: PEP 8 (https://peps.python.org/pep-0008/) + PEP 257 / Google-style Docstrings (конфігурація ruff у pyproject.toml, регламент у docs/coding-convention.md).

Первинний аудит Ruff (до виправлень, logs/lab6-lint-before.txt): виявлено 75 порушень (відсутні docstring-и, невідсортовані імпорти, невикористаний імпорт re, довгі рядки > 100, неланцюгові raise у except, зайвий вираз parsed.port).

Виконані дії:
- усі модулі src/models.py, src/repository.py, src/audit.py, src/service.py, src/api.py приведено до PEP 8 без зміни зовнішньої поведінки;
- додано повні Google-style docstring-и для кожного модуля, класу та публічного методу/функції (Args, Attributes, Returns, Raises, Contract, Traceability);
- повторний аудит Ruff (logs/lab6-lint-after.txt): 0 помилок;
- аудит відповідності глосарію (scripts/check_glossary.py): PASS (16/16 операцій OpenAPI).

---

# 2. Структура згенерованої документації та результати її перевірки

Сформовані артефакти документації:
1. Специфікація тегів документування: docs/docstring-tags-spec.md та output/pdf/lab6-docstring-tags.pdf
2. Автодокументація Python-модулів (Sphinx 9.2.0, autodoc + napoleon + viewcode): output/autodoc/html/, output/autodoc/lab6-autodoc-sphinx.html, output/pdf/lab6-autodoc-sphinx.pdf
3. REST API-довідник (синхронізований зі spec/openapi.json v1.1.0, 16 операцій, 14 DTO): docs/api-reference.md
4. Інструкція з розгортання та запуску: README.md
5. Посібник користувача (сценарії SCN-01..SCN-08 включно з ADD-001): docs/user-guide.md

Результати автоматизованої перевірки (scripts/verify_lab6_docs.py):
- Перевірка README у контрольованому середовищі: PASS (CLI --help, smoke-тести, запуск сервера й команда /health з README)
- Перевірка API-документації проти коду та OpenAPI: PASS (перевірено 43 Python-символів, 16 REST-операцій, 14 схем)
- Перевірка посібника користувача проти живого HTTP API: PASS (7 перевірок, зокрема виконання прикладів PowerShell із посібника)

---

# 3. Завершена матриця простежуваності та автоматичний аудит RTM

Результати аудиту scripts/audit_traceability.py (logs/lab6-rtm-audit.json):
- Статус: PASS
- Рядків вимог у RTM: 14 (очікувано 14)
- Критеріїв прийняття (AC): 26 (відсутніх: 0)
- Порожніх комірок: 0
- Неіснуючих тестів: 0
- Тестів без вимог: 0
- Неіснуючих посилань на код/документи: 0

# Завершена матриця простежуваності вимог (RTM) — ЛР6

**Дата актуалізації:** 2026-11-30  
**База специфікації:** [`spec/srs.md`](srs.md) (v1.0) + [`spec/addendum-001-collection-rename.md`](addendum-001-collection-rename.md) (`ADD-001`), OpenAPI `1.1.0` ([`spec/openapi.json`](openapi.json))  
**Автоматичний аудит:** [`scripts/audit_traceability.py`](../scripts/audit_traceability.py) (`logs/lab6-rtm-audit.json`)

---

## 1. Наскрізна матриця вимог (`REQ-*` -> `AC-*` -> Тікет -> Тести -> Код -> Інтерфейс -> Документація)

| ID вимоги | Критерій прийняття (AC) | Тікет | Тест(и) | Модуль / символ коду | Елемент інтерфейсу (API / межа UI) | Розділ документації | Статус |
|---|---|---|---|---|---|---|---|
| `REQ-F-001` | `AC-F-001.1`, `AC-F-001.2`, `AC-F-001.3` | `TEST-01`, `FEAT-01` (`docs/sdd-backlog.md`) | `test_api.py::test_reference_lifecycle`, `test_api.py::test_input_rejection`, `test_api.py::test_malformed_json_and_atomic_update`, `test_bdd_scenarios.py::test_scn_01_create_valid_reference`, `test_bdd_scenarios.py::test_scn_02_reject_invalid_or_unsafe_url`, `test_smoke.py::test_create_reference` | `src/models.py::Reference`, `src/models.py::Catalog.add_reference`, `src/service.py::validate_reference`, `src/service.py::Service.dispatch` | `POST /api/v1/references` (`createReference`); форма збереження UI поза серверним обсягом | `docs/user-guide.md` (§3.2), `docs/api-reference.md` (`createReference`), `README.md` | `PASS` |
| `REQ-F-002` | `AC-F-002.1`, `AC-F-002.2` | `TEST-02`, `FEAT-02` (`docs/sdd-backlog.md`) | `test_api.py::test_categories`, `test_api.py::test_reference_lifecycle`, `test_bdd_scenarios.py::test_scn_01_create_valid_reference`, `test_smoke.py::test_catalog_initialization` | `src/models.py::Catalog`, `src/models.py::Reference`, `src/service.py::Service.dispatch` | `GET /api/v1/categories` (`listCategories`), `POST /api/v1/categories` (`createCategory`), `POST /api/v1/references` (`createReference`) | `docs/user-guide.md` (§3.1, §3.2), `docs/api-reference.md` (`listCategories`, `createCategory`) | `PASS` |
| `REQ-F-003` | `AC-F-003.1`, `AC-F-003.2` | `TEST-04`, `FEAT-04` (`docs/sdd-backlog.md`) | `test_api.py::test_collections`, `test_bdd_scenarios.py::test_scn_07_collection_management`, `test_verification.py::test_restart_preserves_collections_categories` | `src/models.py::Collection`, `src/models.py::Collection.add_reference`, `src/models.py::Collection.remove_reference`, `src/service.py::Service.collection` | `GET /api/v1/collections` (`listCollections`), `POST /api/v1/collections` (`createCollection`), `GET /api/v1/collections/{id}` (`getCollectionById`), `DELETE /api/v1/collections/{id}` (`deleteCollection`), `POST /api/v1/collections/{id}/references/{ref_id}` (`addReferenceToCollection`), `DELETE /api/v1/collections/{id}/references/{ref_id}` (`removeReferenceFromCollection`) | `docs/user-guide.md` (§3.5), `docs/api-reference.md` (`Collections`) | `PASS` |
| `REQ-F-004` | `AC-F-004.1`, `AC-F-004.2` | `TEST-03`, `FEAT-03` (`docs/sdd-backlog.md`) | `test_api.py::test_reference_lifecycle`, `test_api.py::test_search_filter_and_pagination`, `test_bdd_scenarios.py::test_scn_04_faceted_search`, `test_verification.py::test_model_rules` | `src/models.py::Reference.add_tag`, `src/models.py::Reference.remove_tag`, `src/models.py::Reference.matches_tag`, `src/models.py::Reference.has_facet` | Поле `tags` у `POST /api/v1/references`, `PUT /api/v1/references/{id}`, query-параметр `tags` у `GET /api/v1/references` | `docs/user-guide.md` (§1, §3.2, §3.3), `docs/api-reference.md` (`ReferenceResponseDto`) | `PASS` |
| `REQ-F-005` | `AC-F-005.1`, `AC-F-005.2` | `TEST-03`, `FEAT-03` (`docs/sdd-backlog.md`) | `test_api.py::test_search_filter_and_pagination`, `test_api.py::test_bad_pagination`, `test_bdd_scenarios.py::test_scn_03_conjunctive_tag_filtering_and_latency`, `test_bdd_scenarios.py::test_scn_04_faceted_search` | `src/models.py::Catalog.filter_by_tags`, `src/service.py::Service.dispatch` | `GET /api/v1/references?tags=...` (`listReferences`); інтерактивна хмара тегів UI поза серверним обсягом | `docs/user-guide.md` (§3.3), `docs/api-reference.md` (`listReferences`) | `PASS` |
| `REQ-F-006` | `AC-F-006.1`, `AC-F-006.2` | `TEST-04`, `FEAT-04` (`docs/sdd-backlog.md`) | `test_api.py::test_search_filter_and_pagination`, `test_bdd_scenarios.py::test_scn_06_full_text_search`, `test_verification.py::test_model_rules` | `src/models.py::Catalog.search`, `src/service.py::Service.dispatch` | `GET /api/v1/references?q=...` (`listReferences`); панель швидкого пошуку UI поза серверним обсягом | `docs/user-guide.md` (§3.3), `docs/api-reference.md` (`listReferences`) | `PASS` |
| `REQ-F-007` | `AC-F-007.1` | `TEST-04`, `FEAT-04` (`docs/sdd-backlog.md`) | `test_api.py::test_reference_lifecycle`, `test_api.py::test_categories` | `src/repository.py::reference_dto`, `src/service.py::Service.dispatch` | `GET /api/v1/references/{id}` (`getReferenceById` повертає повні дані; візуальна HTML-картка UI поза серверним обсягом) | `docs/user-guide.md` (§1, §3.4), `docs/api-reference.md` (`getReferenceById`) | `PARTIAL (API PASS; UI Out-of-Scope)` |
| `REQ-F-008` | `AC-F-008.1`, `AC-F-008.2` | `TEST-04`, `FEAT-04` (`docs/sdd-backlog.md`) | `test_api.py::test_reference_lifecycle`, `test_api.py::test_malformed_json_and_atomic_update`, `test_api.py::test_collections`, `test_bdd_scenarios.py::test_scn_07_collection_management` | `src/models.py::Catalog.remove_reference`, `src/service.py::Service.dispatch` | `PUT /api/v1/references/{id}` (`updateReference`), `DELETE /api/v1/references/{id}` (`deleteReference`) | `docs/user-guide.md` (§3.4), `docs/api-reference.md` (`updateReference`, `deleteReference`) | `PASS` |
| `REQ-F-009` | `AC-F-009.1`, `AC-F-009.2`, `AC-F-009.3`, `AC-F-009.4`, `AC-F-009.5` | `LAB5-04` (`docs/tickets/LAB5-04.md`) | `test_addendum.py::test_rename_preserves_identity_links_and_persistence`, `test_addendum.py::test_rename_invalid_is_atomic`, `test_addendum.py::test_rename_missing_and_max_length` | `src/service.py::collection_name`, `src/service.py::Service.dispatch`, `src/audit.py::Audit.write` | `PUT /api/v1/collections/{id}` (`updateCollection`) | `docs/user-guide.md` (§3.5), `docs/api-reference.md` (`updateCollection`), `spec/addendum-001-collection-rename.md` | `PASS` |
| `REQ-NF-001` | `AC-NF-001.1` | `TEST-03`, `VERIF-ALL` (`docs/sdd-backlog.md`) | `test_verification.py::test_sla_1000_references`, `test_bdd_scenarios.py::test_scn_03_conjunctive_tag_filtering_and_latency` | `src/models.py::Catalog.filter_by_tags`, `src/models.py::Catalog.search`, `src/service.py::Service.dispatch` | `GET /api/v1/health` (`getHealthStatus`), `GET /api/v1/references` (`listReferences`); доменний SLA < 50 мс перевірено (не UI latency) | `docs/user-guide.md` (§2, §3.3), `docs/api-reference.md` (`getHealthStatus`) | `PASS (Domain SLA)` |
| `REQ-NF-002` | `AC-NF-002.1` | `VALID-UX` (`docs/sdd-backlog.md`) | `docs/lab5-human-validation.md` (оцінка меж); не тестовано авто-браузером (API-обсяг) | `src/service.py::validate_reference` (мінімум обов'язкових полів: лише `title` і `url`) | UI-критерій «до 3 кліків» — **поза серверним обсягом** (задокументована межа для майбутнього SPA-клієнта) | `README.md` (§6), `docs/user-guide.md` (§1), `docs/lab6-human-validation.md` | `BOUNDARY (UI Out-of-Scope)` |
| `REQ-NF-003` | `AC-NF-003.1` | `TEST-02`, `FEAT-02` (`docs/sdd-backlog.md`) | `test_api.py::test_categories`, `test_bdd_scenarios.py::test_scn_05_category_deletion_fallback`, `test_verification.py::test_save_failure_rollback_and_error_log`, `test_verification.py::test_restart_preserves_collections_categories`, `test_verification.py::test_corrupt_store_fails_without_overwrite` | `src/models.py::Catalog.remove_category`, `src/repository.py::Repository.load`, `src/repository.py::Repository.save`, `src/service.py::Service.execute` | `DELETE /api/v1/categories/{name}` (`deleteCategory`); атомарний файл `data/catalog.json` | `docs/user-guide.md` (§3.1, §4), `README.md` (§3), `docs/api-reference.md` (`deleteCategory`) | `PASS` |
| `REQ-NF-004` | `AC-NF-004.1` | `TEST-01`, `FEAT-01` (`docs/sdd-backlog.md`) | `test_api.py::test_input_rejection`, `test_api.py::test_malformed_json_and_atomic_update`, `test_bdd_scenarios.py::test_scn_02_reject_invalid_or_unsafe_url`, `test_audit_fixes.py::test_malformed_path_is_logged_as_problem` | `src/models.py::Reference.validate`, `src/service.py::validate_reference`, `src/api.py::Application.__call__`, `src/api.py::problem` | Валідація `http://`/`https://` (`422 UNSAFE_URL_PROTOCOL`), UTF-8 path, HTML-екранування JSON (`<`, `>`, `&`), заголовок `X-Content-Type-Options: nosniff` | `docs/user-guide.md` (§3.2, §4, §5), `README.md` (§5), `docs/api-reference.md` (`ProblemDetails`) | `PASS` |
| `REQ-NF-005` | `AC-NF-005.1` | `VERIF-ALL`, `DOC-RTM`, `GATE-FINAL` (`docs/sdd-backlog.md`) | `test_api.py::test_health_persistence_and_audit`, `test_verification.py::test_openapi_valid_and_backwards_compatible`, `test_audit_fixes.py::test_health_reports_current_contract_version`, `test_audit_fixes.py::test_report_status_never_promotes_failed_or_missing_evidence`, `test_audit_fixes.py::test_generated_report_keeps_failed_status` | `src/models.py`, `src/repository.py`, `src/audit.py::Audit`, `src/service.py::Service`, `src/api.py::create_app` | Поділ шарів API/Service/Models/Repository/Audit, PEP 8 + Sphinx autodoc (`output/autodoc/`), `logs/runtime/api.jsonl` | `docs/coding-convention.md`, `docs/docstring-tags-spec.md`, `docs/api-reference.md`, `README.md` | `PASS` |

---

## 2. Зведена перевірка повноти трасування

- **Загальна кількість вимог:** 14 (`REQ-F-001`..`REQ-F-009`, `REQ-NF-001`..`REQ-NF-005`), покриття матрицею: **14/14 (100%)**.
- **Критерії прийняття (`AC-*`):** **26/26** прив'язані до відповідних рядків.
- **Операції OpenAPI (`spec/openapi.json` v1.1.0):** **16/16** (`listReferences`, `createReference`, `getReferenceById`, `updateReference`, `deleteReference`, `listCollections`, `createCollection`, `getCollectionById`, `updateCollection`, `deleteCollection`, `addReferenceToCollection`, `removeReferenceFromCollection`, `listCategories`, `createCategory`, `deleteCategory`, `getHealthStatus`).
- **Задокументовані межі:** `REQ-F-007` (візуальна HTML-картка) та `REQ-NF-002` (UX «до 3 кліків») чесно позначені як такі, що потребують окремого фронтенд-клієнта поза серверним обсягом API.

---

# 4. Фінальна верифікація, валідація та рішення FINAL-GATE

Результати тестів (.\lab5.ps1 test / audit):
.....................................................                    [100%]
53 passed in 22.78s
Покриття моделей (src/models.py): 98.00% (поріг >= 95%)
Загальне покриття src: 95.59%
Контроль вимкнення операцій: PASS (9/9 перевірок)

# Завершальна валідація системи відносно початкового задуму — ЛР6

**Дата:** 2026-11-30  
**Студент (Власник продукту):** Андрій Волошин, гр. КН-31  
**Агент виконання:** Antigravity Coding Assistant  
**Базові орієнтири:** [`spec/concept.md`](../spec/concept.md), [`logs/sked-summary.md`](../logs/sked-summary.md), [`spec/srs.md`](../spec/srs.md), [`spec/addendum-001-collection-rename.md`](../spec/addendum-001-collection-rename.md)

---

## 1. Порівняння фактичної системи з початковим задумом (`spec/concept.md`)

Початковий задум до SKED-діалогу полягав у створенні швидкого локального інструменту для збереження, систематизації та оперативного пошуку дизайн-референсів без зайвого тертя та хмарних залежностей.

| Елемент початкового задуму | Стан у фактичній системі | Оцінка відповідності |
|---|---|---|
| Швидке збереження референсу (`FR-1`) | Реалізовано `Reference` + `POST /api/v1/references` з санітизацією `http://`/`https://` та нормалізацією тегів | **Відповідає** |
| Категорія 1:1 та колекції N:M (`FR-2`) | Реалізовано `Catalog`, `Collection`, fallback на `General` без втрати даних, і `ADD-001` (`PUT /collections/{id}` — перейменування без перестворення дошки) | **Відповідає (розширено через ADD-001)** |
| Повнотекстовий пошук (`FR-3`) | Реалізовано нечутливий до регістру пошук у `title`, `notes`, `tags` (`Catalog.search`, `?q=`) | **Відповідає** |
| Миттєва фільтрація за тегами (`FR-4`) | Реалізовано AND-фільтрацію та фасети `namespace:value` (`Catalog.filter_by_tags`, `?tags=`), доменний SLA < 0.5 мс для 1000 референсів | **Відповідає (домен/API)** |
| Локальність та надійність збереження | Атомарне збереження JSON (`data/catalog.json`), відкат copy-on-write, структурований аудит (`logs/runtime/api.jsonl`) | **Відповідає** |
| Браузерний UI («сітка карток», «до 3 кліків» `REQ-NF-002`, `REQ-F-007`) | Реалізовано серверну частину та REST API; окремий веб-UI не створювався в цьому циклі | **Задокументована межа (Out-of-Scope серверного етапу)** |

---

## 2. Рішення завершальної валідації (Людина-інженер)

1. У межах затвердженого серверного обсягу (доменна модель + локальний REST API v1.1.0 + `ADD-001`) система **розв'язує поставлену задачу**: дизайнер або інтеграційний клієнт може зберігати референси, шукати їх комбінованими фільтрами, групувати в колекції, перейменовувати дошки без втрати зв'язків та безпечно керувати категоріями без втрати даних.
2. Зафіксована межа щодо відсутності браузерного графічного інтерфейсу (`REQ-NF-002`, візуальна картка `REQ-F-007`) не приховується під виглядом виконаної вимоги — вона явно позначена в `README.md`, `docs/user-guide.md` та `spec/traceability-matrix.md` як кандидат для окремого наступного SDD-циклу (фронтенд-клієнта).
3. **Результат людської валідації та рішення `FINAL-GATE`:** **GO** (закриття навчального SDD-циклу в затверджених серверних межах згідно з вибором користувача від 2026-11-30).



Рішення FINAL-GATE: GO (logs/lab6-final-gate.md).
Історія комітів:
f3560d0 docs: complete lab6 — coding convention, Sphinx autodoc, RTM audit, FINAL-GATE GO
2cf24e2 gate: finalize lab5 human approval baseline before lab6
1045c2f docs: record delegated validation and deliver corrected lab5 protocol
83c0542 fix: close audit defects and verify delegated acceptance with reproducible evidence
ec7cb68 test: capture audit regressions before fixes and formalize addendum ticket
2e707f8 docs: deliver lab5 protocol, traceability, form answers and validation checklist
fa99b25 refactor: share collection validation and automate contract regression checks
3e91a49 feat: implement ADD-001 collection rename preserving associations
6a34f6b test: record eight failing ADD-001 acceptance tests before implementation
1b9e1e8 spec: define ADD-001 collection rename and preserve baseline contract

---

# 5. Відповіді на питання Google Форми та висновки

# Відповіді до Google Форми — Лабораторна робота №6

**Студент:** Андрій Волошин  
**Група:** КН-31  
**Електронна адреса:** `voloshyn.andrii_kn31@edu.kpi.ua`

---

## Текстові поля та посилання для форми

### Що таке кодінг конвенція?
Кодінг конвенція (Coding Convention) — це формалізований набір правил і стандартів оформлення вихідного коду для конкретної мови програмування або проєкту: правила відступів, довжини рядків, порядку імпортів, іменування сутностей/методів/змінних, структури модулів, документуючих коментарів (docstrings) та обробки винятків.

### Яку роль виконує кодінг конвенція?
Кодінг конвенція забезпечує єдиний, передбачуваний та читабельний стиль усього репозиторію незалежно від того, хто змінює код (людина чи кодинговий агент). Вона зменшує когнітивне навантаження під час рев'ю, запобігає появі прихованих дефектів (мертвий код, неініціалізовані або зайві імпорти, втрачені ланцюжки винятків), гарантує сумісність з інструментами автодокументації (Sphinx) та дозволяє автоматизовано контролювати якість коду лінтерами у CI/SDD-конвеєрі.

### Додайте лінк на обрану кодінг конвенцію
`https://peps.python.org/pep-0008/` (додатково PEP 257: `https://peps.python.org/pep-0257/` та локальна специфікація проєкту у `docs/coding-convention.md` / `pyproject.toml`).

### Додайте лінк на git репозиторій вашого проєкту
`https://github.com/voloshyyn/web-app_for_design-references` (фінальний стан зафіксовано тегом `v1.1.0-lab6-final`).

---

## Контрольні питання

### 1. Які основні види тегів для генерації документації ви знаєте?
1. **Структурні / секційні теги Google-style (обробляються `sphinx.ext.napoleon`) та PEP 257:** `Args:` (вхідні параметри та їх обмеження), `Attributes:` (поля класів/dataclass), `Returns:` (тип та семантика результату), `Raises:` (винятки та умови їх генерації), `Note:` / `Contract:` (інваріанти, атомарність, потокобезпечність), `Example:` (приклади виклику), а також власний SDD-тег `Traceability:` для прив'язки до `REQ-*`/`AC-*`.
2. **reStructuredText / Sphinx-директиви та поля (`reST`):** `:param name:`, `:type name:`, `:return:`, `:rtype:`, `:raises Exc:`, `:ivar attr:`, директиви `.. automodule::`, `.. autoclass::`, `.. note::`.
3. **Теги Javadoc / JSDoc / Doxygen (для порівняння в інших стеках):** `@param`, `@return`, `@throws`, `@author`, `@version`, `@deprecated`, `@see`, `@since`.
4. **Контрактні теги OpenAPI 3.0.3:** `operationId`, `summary`, `description`, `tags`, `deprecated`, а також розширення `x-req-id` для наскрізного трасування вимог.

### 2. Опишіть цикл розробки довідника користувача?
Цикл розробки документації користувача в SDD включає такі етапи:
1. **Аналіз аудиторії та сценаріїв:** визначення класів користувачів (у нас — UI/UX дизайнер та арт-директор за SRS 2.2) і переліку реалізованих користувацьких сценаріїв (`SCN-01`..`SCN-08` з урахуванням адендуму `ADD-001`).
2. **Узгодження термінології:** опора на єдиний глосарій предметної області (`spec/glossary.md`) та фактичний інтерфейс реалізованої системи (маршрути REST API, назви полів DTO, коди помилок).
3. **Створення структури й чернетки (з участю агента):** опис передумов, запуску, покрокових сценаріїв, очікуваних результатів, форматів помилок та меж системи (`docs/user-guide.md`).
4. **Верифікація проти фактичної системи:** обов'язкове виконання задокументованих сценаріїв і прикладів на реальному запущеному сервері (`scripts/verify_lab6_docs.py`) для перевірки точності команд, маршрутів, полів та відповідей.
5. **Рев'ю людиною та супровід:** перевірка зрозумілості й повноти студентом, фіксація зв'язку з матрицею простежуваності (`spec/traceability-matrix.md`) та оновлення при появі нових адендумів.

### 3. Чим документація користувача відрізняється від API-довідника та як перевіряється її відповідність системі?
- **Відмінність за аудиторією та змістом:**
  - **API-довідник** орієнтований на розробників та інтеграторів: він описує внутрішні модулі, класи, методи, сигнатури функцій, типи параметрів, винятки (`Sphinx autodoc`), а також REST-ендпоінти, схеми DTO та статус-коди (`spec/openapi.json` -> `docs/api-reference.md`).
  - **Документація користувача (`docs/user-guide.md`)** орієнтована на кінцевого користувача й вирішення його прикладних задач: вона пояснює робочі процеси у вигляді послідовних сценаріїв (*«як зберегти референс»*, *«як знайти за кількома тегами»*, *«як перейменувати дошку без втрати зв'язків»*), очікувані результати та дії при помилках, без заглиблення у внутрішні класи коду.
- **Перевірка відповідності системі:** виконується не лише читанням тексту, а практичним прогоном усіх задокументованих кроків проти працюючого застосунку (`scripts/verify_lab6_docs.py` запускає реальний HTTP-сервер, відтворює послідовності дій з `docs/user-guide.md` і звіряє маршрути, назви полів, HTTP-статуси та реакції на помилки, а також перевіряє використання термінів із `spec/glossary.md`).

### 4. Яку проблему в конвеєрі з кодинговим агентом розв’язує Coding Convention?
У конвеєрі з ШІ-кодинговим агентом кожна ітерація генерації коду (нові фічі, тести, фікси після аудиту або реалізація адендумів) може вносити різний стиль форматування, непослідовні імена змінних, зайві імпорти, пропуск docstring-ів або неоднаковий стиль обробки винятків («стилістичний дрейф»). Coding Convention разом з автоматизованим лінтером (`ruff`) розв'язує проблему **відтворюваності, узгодженості та верифікованості коду, згенерованого агентом**: вона задає детермінований машинний стандарт якості, автоматично відсікає стилістичні та контрактні відхилення, гарантує сумісність із генератором документації (Sphinx) і утримує єдину термінологію предметної області між специфікацією, кодом, тестами й документацією.

---

## Висновки
У ході виконання лабораторної роботи №6 завершено наскрізний SDD-цикл розробки системи каталогізації та швидкого пошуку дизайн-референсів (`web-app_for_design-references`), який охоплює шість послідовних етапів:
- ЛР1: створення інфраструктури керування артефактами та початкового задуму;
- ЛР2: формування формалізованої специфікації SRS v1.0 за підсумками SKED-діалогу та проходження `SPEC-GATE`;
- ЛР3: перетворення вимог на керований SDD-план, систему тікетів і реєстр ризиків (`PLAN-GATE`);
- ЛР4: проєктування формального OpenAPI 3.0.3 контракту та його перевірка через mock API (`API-GATE`);
- ЛР5: програмна реалізація REST API на Python, локального атомарного JSON-сховища, журналювання аудиту та керована зміна специфікації через адендум `ADD-001` (`REQ-F-009`) за циклом TDD і рефакторингу;
- ЛР6: приведення коду до єдиної Coding Convention (PEP 8 + PEP 257 / Google-style Docstrings, 0 зауважень `ruff` замість 75 первинних), перевірка відповідності глосарію, автоматична генерація технічної документації засобами Sphinx і OpenAPI-генератора, створення README та посібника користувача, автоматизована перевірка документації проти фактичного коду й живого HTTP API, завершення та аудит матриці простежуваності (14/14 вимог, 26/26 критеріїв прийняття, 16/16 операцій, 30/30 тестів без сирітських або порожніх зв'язків).

За результатами фінальної верифікації (`53 passed`, 98.0% покриття моделей, 9/9 виявлених fault-injection проб, PASS усіх документаційних та RTM-аудитів) та людської валідації відносно початкового задуму прийнято рішення контрольної точки **`FINAL-GATE: GO`** у затверджених серверних межах REST API (із чесним документуванням винесення графічного веб-інтерфейсу поза серверний обсяг). Фінальний стан репозиторію зафіксовано стабільним Git-тегом.

---

## Файли для завантаження у Google Форму
1. Протокол виконання ЛР6: `output/pdf/lab6-report.pdf` (вихідний Markdown: `docs/lab6-report.md`)
2. Опис тегів документації програмного коду: `output/pdf/lab6-docstring-tags.pdf` (вихідний Markdown: `docs/docstring-tags-spec.md`)
3. Документація від генератора автодокументації (Sphinx): `output/pdf/lab6-autodoc-sphinx.pdf` (або `output/autodoc/lab6-autodoc-sphinx.html` / `output/autodoc/lab6-autodoc-sphinx.zip`)
4. Файли коду, оформлені за конвенцією: `output/lab6-src-formatted.zip`
