# Підсумковий журнал SDD-проєкту — Лабораторні роботи 1–6

**Проєкт:** Система каталогізації та швидкого пошуку дизайн-референсів (`web-app_for_design-references`)  
**Автор:** Андрій Волошин (гр. КН-31)  
**Період циклу:** 2026-10-03 — 2026-11-30  
**Фінальна версія контракту:** OpenAPI `1.1.0`

---

## 1. Підсумок проходження наскрізного SDD-циклу

| Етап | Основні артефакти | Ключовий результат |
|---|---|---|
| **ЛР1** | `spec/concept.md`, `docs/git-workflow.md`, `logs/git-gate.md`, `src/models.py` (чернетка) | Ініціалізовано репозиторій, конвенцію Git (`spec:`, `feat:`, `test:`, `docs:`, `gate:`) та початковий задум системи |
| **ЛР2** | `logs/sked-summary.md`, `spec/glossary.md`, `spec/srs.md`, `spec/bdd-scenarios.md`, `logs/spec-gate.md` | Проведено SKED-діалог (5 ітерацій), формалізовано IEEE 830 SRS v1.0 (`REQ-F-001..008`, `REQ-NF-001..005`) та `SCN-01..07`; пройдено `SPEC-GATE` |
| **ЛР3** | `docs/sdd-backlog.md`, `docs/risk-register.md`, `scripts/calculate_cpm_and_gantt.py`, `logs/plan-gate.md` | Декомпозовано вимоги у тікети з ізоляцією `TEST-*` перед `FEAT-*`, розраховано критичний шлях CPM і реєстр ризиків; пройдено `PLAN-GATE` |
| **ЛР4** | `spec/openapi.yaml`, `spec/openapi.json`, `spec/openapi-baseline.json`, `scripts/mock_server.py`, `logs/api-gate.md` | Спроєктовано OpenAPI 3.0.3 контракт (15 базових операцій), DTO, RFC 7807 `ProblemDetails`; перевірено через Mock API; пройдено `API-GATE` |
| **ЛР5** | `src/api.py`, `src/service.py`, `src/repository.py`, `src/audit.py`, `spec/addendum-001-collection-rename.md`, `tests/test_api.py`, `tests/test_addendum.py`, `docs/tickets/LAB5-04.md` | Виконано програмну реалізацію REST API та атомарного JSON-сховища, додано аудит, реалізовано `ADD-001` (`REQ-F-009`) за циклом TDD, підтверджено 53 тестами та `logs/lab5-human-approval.json` |
| **ЛР6** | `pyproject.toml`, `docs/coding-convention.md`, `docs/docstring-tags-spec.md`, `docs/api-reference.md`, `output/autodoc/`, `README.md`, `docs/user-guide.md`, `spec/traceability-matrix.md`, `logs/lab6-*` | Код приведено до PEP 8 / PEP 257 (0 помилок Ruff), перевірено відповідність глосарію, згенеровано Sphinx і OpenAPI документацію, виконано автоперевірки README/API/UserGuide, завершено й проаудитовано RTM (14/14 вимог), прийнято `FINAL-GATE: GO` |

---

## 2. Перелік створених адендумів

- **`ADD-001` (`spec/addendum-001-collection-rename.md`, вимога `REQ-F-009`, тікет `LAB5-04`):** Додано операцію `PUT /api/v1/collections/{id}` (`updateCollection`) для перейменування тематичної дошки без зміни `id`, `description` та прив'язаних `reference_ids`. Контракт оновлено до версії `1.1.0` зі збереженням 100% зворотної сумісності базових 15 операцій (`spec/openapi-baseline.json`).

---

## 3. Основні людські рішення протягом циклу

1. **SKED-діалог (ЛР2):** Відхилено вбудований Computer Vision і складну реляційну ієрархію категорій на користь пласких тегів + фасетів `namespace:value`; замінено каскадне видалення референсів при видаленні категорії на безпечне перепризначення в `General`; зафіксовано AND-семантику фільтрації та точні числові SLA (`< 50 мс`).
2. **Планування (ЛР3):** Розділено задачі `TEST-*` і `FEAT-*`, додано проміжну точку `GATE-CORE` після реалізації безпеки URL/XSS і збережено `Gate` виключно за людиною.
3. **Реалізація та адендум (ЛР5):** Авторизовано та затверджено `ADD-001` (`PUT /collections/{id}`), погоджено результати 53 тестів, 9 перевірок вимкнення операцій та делегованого HTTP-сценарію (`logs/lab5-human-approval.json`).
4. **Фінальна валідація (ЛР6):** Підтверджено завершення циклу на контрольній точці `FINAL-GATE` зі статусом **`GO`** у затверджених серверних межах (із чесним зазначенням, що веб-UI винесено поза серверний обсяг для можливого наступного циклу).

