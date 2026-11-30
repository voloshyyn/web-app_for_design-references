Design Reference Catalog — API Documentation (v1.1.0)
========================================================

Автоматично згенерована технічна документація системи каталогізації та швидкого пошуку дизайн-референсів
(``web-app_for_design-references``), побудована за вихідними модулями Python (``src/``) у межах SDD-циклу.

Архітектура системи
-------------------

Система побудована за багатошаровою архітектурою:

1. **Transport / Contract Layer** (``src.api``): WSGI-маршрутизація на базі ``spec/openapi.json`` v1.1.0,
   парсинг JSON/UTF-8, уніфіковані помилки RFC 7807 (``application/problem+json``), HTML-безпечне екранування JSON.
2. **Application Service Layer** (``src.service``): бізнес-операції, валідація DTO та copy-on-write транзакції.
3. **Domain Model Layer** (``src.models``): сутності ``Reference``, ``Collection``, агрегат ``Catalog``,
   нормалізація тегів, фасетний пошук, кон'юнктивна фільтрація (AND) та захист цілісності (fallback ``General``).
4. **Persistence Layer** (``src.repository``): атомарне збереження у JSON через тимчасовий файл і ``os.replace``.
5. **Audit Layer** (``src.audit``): потокобезпечний структурований журнал подій JSONL без витоку чутливих даних.

.. toctree::
   :maxdepth: 3
   :caption: Модулі Python API

   modules

