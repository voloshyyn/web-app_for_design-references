# Перевірка README в ізольованому середовищі — ЛР6

- **Статус:** `PASS`
- **Наявність обов'язкових розділів:** True

| Перевірка | Статус | Деталі |
|---|---|---|
| `python -m src.api --help` | PASS | `usage: api.py [-h] [--port PORT]` |
| `pytest tests/test_smoke.py -q` | PASS | `..                                                                       [100%]
2 passed in 0.02s` |
| `README PowerShell health example` | PASS | `` |
| `GET /api/v1/health on clean store` | PASS | `{'status': 'healthy', 'version': '1.1.0', 'service': 'design-reference-catalog-api', 'timestamp': '2026-11-30T21:15:57.238075+00:00', 'latency_target_ms': 50}` |
