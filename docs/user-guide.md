# Посібник користувача — Каталог дизайн-референсів

**Версія системи:** `1.1.0` (REST API + Доменне ядро)  
**Базова URL-адреса сервера:** `http://127.0.0.1:8000/api/v1`  
**Узгоджено з:** [`spec/srs.md`](../spec/srs.md), [`spec/glossary.md`](../spec/glossary.md), [`spec/addendum-001-collection-rename.md`](../spec/addendum-001-collection-rename.md)

---

## 1. Призначення та основні поняття

Система призначена для дизайнерів, арт-директорів і продуктових команд, щоб швидко зберігати візуальні матеріали (**Референси**), класифікувати їх та миттєво знаходити потрібні зразки за тегами або текстом.

Ключові терміни (відповідно до [`spec/glossary.md`](../spec/glossary.md)):

- **Референс (`Reference`)** — основний об'єкт каталогу з обов'язковими `title`, `url` (`http://` або `https://`), `category` (за замовчуванням `General`) та опціональними `image_url`, `tags`, `notes`.
- **Категорія (`Category`)** — взаємовиключна група верхнього рівня (1:1 з референсом). Системні категорії за замовчуванням: `General`, `UI/UX`, `Branding`, `3D`, `Typography`, `Motion`.
- **Колекція (`Collection`)** — тематична дошка проєкту (відношення N:M із референсами). Один референс може входити в 0, 1 або декілька колекцій.
- **Тег (`Tag`) та фасетний тег (`Facet Tag`)** — мітки-дескриптори, що автоматично нормалізуються (нижній регістр, без пробілів по краях та без початкового `#`). Фасети мають формат `namespace:value`, наприклад `style:swiss` або `color:dark`.

> **Межа інтерфейсу:** Поточна версія надає локальний HTTP REST API. Графічний браузерний інтерфейс (сітка карток `REQ-F-007` та підрахунок кліків `REQ-NF-002`) реалізується окремим фронтенд-клієнтом поверх цього API.

---

## 2. Початок роботи

Запустіть локальний сервер у PowerShell із кореня проєкту:

```powershell
.\lab5.ps1 serve
```

Перевірте готовність сервісу (`getHealthStatus`):

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -Method Get
```

Очікувана відповідь містить `"status": "healthy"`, `"version": "1.1.0"` і `"latency_target_ms": 50`.

---

## 3. Користувацькі сценарії (SCN-01 — SCN-08)

### 3.1. Робота з категоріями та захист даних (SCN-05, REQ-F-002, REQ-NF-003)

1. **Перегляд доступних категорій (`GET /api/v1/categories`):**
   Повертає перелік об'єктів `{"name": "...", "is_default": true|false}`. Для `General` поле `is_default` завжди `true`.
2. **Створення власної категорії (`POST /api/v1/categories`):**

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/categories" -Method Post `
  -ContentType "application/json" `
  -Body '{"name": "Editorial"}'
```

   Обмеження: `name` — непорожній рядок до 50 символів; повторне створення наявної категорії повертає `400` (`CATEGORY_EXISTS`).
3. **Видалення категорії з каскадним перепризначенням (`DELETE /api/v1/categories/Editorial`):**
   Жоден референс не втрачається: усі референси видаленої категорії автоматично отримують `category: "General"`, а сервер повертає звіт з `reassigned_to: "General"` та `affected_references_count`. Системну категорію `General` видалити не можна (`400`, `PROTECTED_RESOURCE`).

---

### 3.2. Збереження референсу та санітизація URL (SCN-01, SCN-02, REQ-F-001, REQ-F-004, REQ-NF-004)

Для створення референсу надішліть `POST /api/v1/references`:

```powershell
$body = @{
  title = "Swiss Typography Grid"
  url = "https://example.org/swiss-grid"
  category = "Editorial"
  tags = @(" #Minimalism ", "style:swiss")
  notes = "Clean modular grid"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/references" -Method Post `
  -ContentType "application/json" -Body $body
```

**Очікуваний результат (`201 Created`):**
- Створений об'єкт із унікальним `id` та часовою міткою `created_at`.
- Теги нормалізуються автоматично: `["minimalism", "style:swiss"]`.
- Якщо `category` не передано, автоматично призначається `"General"`.

**Правила валідації та безпеки:**
- `title` обов'язковий, непорожній, до 255 символів (інакше `400 VALIDATION_FAILED`).
- `url` та опціональний `image_url` повинні мати абсолютну схему `http://` або `https://`. Спроба передати `javascript:`, `data:` або `ftp:` блокується кодом **`422 UNSAFE_URL_PROTOCOL`**.

---

### 3.3. Кон'юнктивна фільтрація за тегами, пошук і пагінація (SCN-03, SCN-04, SCN-06, REQ-F-005, REQ-F-006)

Для вибірки використовуйте `GET /api/v1/references` з необов'язковими query-параметрами:

| Параметр | Призначення | Приклад |
|---|---|---|
| `tags` | Список тегів/фасетів через кому (логічне **AND** — референс повинен мати *усі* теги) | `tags=minimalism,style:swiss` |
| `q` | Повнотекстовий нечутливий до регістру пошук у `title`, `notes` і `tags` | `q=modular` |
| `category` | Точний фільтр за основною категорією | `category=Editorial` |
| `limit` | Кількість записів на сторінку (`1..100`, за замовчуванням `50`) | `limit=20` |
| `offset` | Зсув від початку вибірки (`>= 0`, за замовчуванням `0`) | `offset=0` |

Приклад комбінованого запиту:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/references?tags=minimalism,style:swiss&q=modular" -Method Get
```

Відповідь має формат `{"items": [...], "total": 1, "limit": 50, "offset": 0}`. Порожній `q=` або відсутні параметри повертають повний каталог. Некоректні `limit`/`offset` повертають `400 VALIDATION_FAILED`.

---

### 3.4. Перегляд, редагування та видалення референсу (REQ-F-007, REQ-F-008)

- **Перегляд картки:** `GET /api/v1/references/{id}` — повертає всі атрибути референсу (`id`, `title`, `url`, `image_url`, `category`, `tags`, `notes`, `created_at`).
- **Редагування:** `PUT /api/v1/references/{id}` — оновлює передані поля (`title`, `image_url`, `category`, `tags`, `notes`), зберігаючи незмінним `url` першоджерела та `id`. При помилці валідації стан не змінюється (атомарність).
- **Видалення:** `DELETE /api/v1/references/{id}` — повертає `204 No Content` та автоматично видаляє `id` з усіх колекцій, до яких був прив'язаний референс.

---

### 3.5. Організація колекцій та перейменування дошки (SCN-07, SCN-08, REQ-F-003, REQ-F-009 / ADD-001)

1. **Створення колекції (`POST /api/v1/collections`):**
   Передайте `{"name": "Q4 Concept", "description": "Grid study"}` -> `201 Created` з новим `id`.
2. **Додавання референсу до колекції (`POST /api/v1/collections/{id}/references/{ref_id}`):**
   Операція ідемпотентна; повертає `200 OK` з оновленим `reference_ids`. Один референс можна додати до кількох колекцій.
3. **Перейменування колекції без перестворення (`PUT /api/v1/collections/{id}`, ADD-001):**

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/collections/<id>" -Method Put `
  -ContentType "application/json" -Body '{"name": "Q4 Approved"}'
```

   - Змінюється **тільки `name`** (1..100 непорожніх символів); `id`, `description` та `reference_ids` залишаються незмінними.
   - Повторний однаковий запит є ідемпотентним. Некоректна назва (`400`) або неіснуюча колекція (`404`) залишають каталог без змін.
4. **Відв'язування референсу та видалення колекції:**
   - `DELETE /api/v1/collections/{id}/references/{ref_id}` (`204`) — прибирає референс лише з цієї колекції, сам референс залишається в каталозі.
   - `DELETE /api/v1/collections/{id}` (`204`) — видаляє дошку без видалення референсів.

---

## 4. Обробка помилок і діагностика

Усі помилки повертаються у стандартному форматі **RFC 7807** (`Content-Type: application/problem+json`) з полями `type`, `title`, `status`, `detail`, `code`, `timestamp`, `instance`:

| HTTP статус | Код (`code`) | Коли виникає і як виправити |
|---|---|---|
| `400` | `VALIDATION_FAILED` | Відсутні обов'язкові поля, перевищено ліміт довжини, неправильний тип або `limit`/`offset` |
| `400` | `MALFORMED_REQUEST` | Некоректний JSON у тілі, перевищення ліміту 1 MiB або невалідний UTF-8 у шляху |
| `400` | `CATEGORY_EXISTS` | Категорія з таким іменем вже існує |
| `400` | `PROTECTED_RESOURCE` | Спроба видалити системну категорію `General` |
| `404` | `RESOURCE_NOT_FOUND` / `CATEGORY_NOT_FOUND` | Неіснуючий `id` референсу/колекції, невідома категорія або маршрут |
| `422` | `UNSAFE_URL_PROTOCOL` | У `url` або `image_url` вказано схему, відмінну від `http://` чи `https://` |
| `500` | `INTERNAL_ERROR` | Помилка запису диска (стан у пам'яті автоматично відкочується, деталі у `logs/runtime/api.jsonl`) |

---

## 5. Вимога щодо безпечного відображення на клієнті

Сервер екранує HTML-чутливі символи (`<`, `>`, `&`) у JSON-відповідях. Будь-який клієнтський інтерфейс повинен виводити значення `title` та `notes` через безпечні текстові вузли (`textContent` у DOM), а не через `innerHTML`.

