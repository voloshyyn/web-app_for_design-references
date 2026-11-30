# Контрольна точка FINAL-GATE — ЛР6

**Дата рішення:** 2026-11-30  
**Рішення:** **`GO`** (у затверджених серверних межах REST API v1.1.0 + доменне ядро)  
**Затверджено:** Андрій Волошин (КН-31, власник проєкту)  
**Машинозчитувані докази:** `logs/lab6-verification.json`, `logs/lab6-lint-after.json`, `logs/lab6-glossary-check.json`, `logs/lab6-readme-verification.json`, `logs/lab6-api-doc-check.json`, `logs/lab6-user-guide-check.json`, `logs/lab6-rtm-audit.json`

---

## Критерії прийняття FINAL-GATE

1. **Код приведено до узгодженої Coding Convention:** PEP 8 + PEP 257 / Google-style Docstrings (`docs/coding-convention.md`, `pyproject.toml`). `ruff check src` — **0 помилок** (було 75 до виправлень).
2. **Узгодженість із глосарієм та наявність docstring-ів:** `scripts/check_glossary.py` — **PASS** (`16/16` операцій OpenAPI, усі канонічні сутності та методи наявні).
3. **Документація відповідає фактичному коду та системі:**
   - Sphinx autodoc зібрано без попереджень (`output/autodoc/html/`, `output/autodoc/lab6-autodoc-sphinx.html`);
   - `docs/api-reference.md` синхронізовано зі `spec/openapi.json` (`16` операцій, `14` схем);
   - `scripts/verify_lab6_docs.py`: `README=PASS`, `API=PASS`, `UserGuide=PASS`.
4. **Матриця простежуваності завершена та не містить розривів:**
   - `spec/traceability-matrix.md` охоплює `14/14` вимог (`REQ-F-001..009`, `REQ-NF-001..005`), `26/26` AC, усі `16` операцій та всі 30 тестових функцій;
   - `scripts/audit_traceability.py` — **PASS** (`0` порожніх комірок, `0` неіснуючих тестів/символів, `0` неприв'язаних тестів).
5. **Актуальні тести та валідація:** `53 passed`, покриття `src/models.py` **98.0%** (>= 95%), fault-detection `9/9`, людська валідація зафіксована у `docs/lab6-human-validation.md`.
6. **Межі системи чесно задокументовані:** браузерний графічний інтерфейс (`REQ-NF-002` ≤ 3 кліки, візуальна картка `REQ-F-007`) явно позначений як позасерверний обсяг.

