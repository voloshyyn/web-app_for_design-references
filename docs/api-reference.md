# REST API Довідник — Design Reference Catalog REST API (v1.1.0)

Цей довідник згенеровано автоматично зі специфікації [`spec/openapi.json`](../spec/openapi.json) (OpenAPI 3.0.3, актуальна версія `1.1.0` з урахуванням `ADD-001`).

- **Базовий URL:** `http://localhost:8000/api/v1`
- **Формат даних:** `application/json; charset=utf-8`
- **Формат помилок:** `application/problem+json` (RFC 7807)

---

## 1. Зведена таблиця операцій

| № | Метод | Шлях | `operationId` | Вимоги (`x-req-id`) | Короткий опис |
|---|---|---|---|---|---|
| 1 | `GET` | `/references` | `listReferences` | `REQ-F-005, REQ-F-006, REQ-NF-001` | List and filter references |
| 2 | `POST` | `/references` | `createReference` | `REQ-F-001, REQ-F-002, REQ-NF-002, REQ-NF-004` | Create a new reference |
| 3 | `GET` | `/references/{id}` | `getReferenceById` | `REQ-F-007` | Get reference details |
| 4 | `PUT` | `/references/{id}` | `updateReference` | `REQ-F-008, REQ-NF-004` | Update reference |
| 5 | `DELETE` | `/references/{id}` | `deleteReference` | `REQ-F-008` | Delete reference |
| 6 | `GET` | `/collections` | `listCollections` | `REQ-F-003` | List all collections |
| 7 | `POST` | `/collections` | `createCollection` | `REQ-F-003` | Create a collection |
| 8 | `GET` | `/collections/{id}` | `getCollectionById` | `REQ-F-003` | Get collection details |
| 9 | `PUT` | `/collections/{id}` | `updateCollection` | `REQ-F-009` | Rename collection preserving references |
| 10 | `DELETE` | `/collections/{id}` | `deleteCollection` | `REQ-F-003` | Delete collection |
| 11 | `POST` | `/collections/{id}/references/{ref_id}` | `addReferenceToCollection` | `REQ-F-003` | Add reference to collection |
| 12 | `DELETE` | `/collections/{id}/references/{ref_id}` | `removeReferenceFromCollection` | `REQ-F-003` | Remove reference from collection |
| 13 | `GET` | `/categories` | `listCategories` | `REQ-F-002` | List all registered categories |
| 14 | `POST` | `/categories` | `createCategory` | `REQ-F-002` | Register a new category |
| 15 | `DELETE` | `/categories/{name}` | `deleteCategory` | `REQ-NF-003` | Delete category with zero-loss fallback |
| 16 | `GET` | `/health` | `getHealthStatus` | `REQ-NF-001, REQ-NF-005` | Service health check |

---

## 2. Детальний опис операцій

### `GET /references` — `listReferences`

- **Опис:** Retrieves references with support for conjunctive tag filtering (AND semantics),
full-text search across title, notes, and tags, and optional category filtering.
- **Теги:** References
- **Трасування SRS:** `REQ-F-005, REQ-F-006, REQ-NF-001`

**Параметри:**

| Ім'я | Розташування | Тип | Обов'язковий | Опис |
|---|---|---|---|---|
| `tags` | `query` | string | Ні | Comma-separated list of tags/facets to filter by (all tags must match - AND semantics) |
| `q` | `query` | string | Ні | Case-insensitive search query matching title, notes, or tags |
| `category` | `query` | string | Ні | Filter by primary category name |
| `limit` | `query` | integer | Ні | Maximum number of records to return |
| `offset` | `query` | integer | Ні | Number of records to skip |

**Відповіді:**

- `200`: List of references matching criteria (`ReferenceListResponse`)
- `400`: Bad request / malformed syntax (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `POST /references` — `createReference`

- **Опис:** Registers a new visual reference. Validates URL protocols against XSS/injections (http:// and https:// only).
Assigns default category 'General' if category is omitted.
- **Теги:** References
- **Трасування SRS:** `REQ-F-001, REQ-F-002, REQ-NF-002, REQ-NF-004`

**Тіло запиту (`application/json`):** `ReferenceCreateDto`

**Відповіді:**

- `201`: Reference created successfully (`ReferenceResponseDto`)
- `400`: Bad request / malformed syntax (`ProblemDetails`)
- `422`: Semantic or security validation violation (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `GET /references/{id}` — `getReferenceById`

- **Опис:** Returns complete details and metadata of an individual reference card.
- **Теги:** References
- **Трасування SRS:** `REQ-F-007`

**Відповіді:**

- `200`: Reference found (`ReferenceResponseDto`)
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `PUT /references/{id}` — `updateReference`

- **Опис:** Updates editable fields of a reference (title, category, tags, notes, image_url).
- **Теги:** References
- **Трасування SRS:** `REQ-F-008, REQ-NF-004`

**Тіло запиту (`application/json`):** `ReferenceUpdateDto`

**Відповіді:**

- `200`: Reference updated successfully (`ReferenceResponseDto`)
- `400`: Bad request / malformed syntax (`ProblemDetails`)
- `404`: Requested resource was not found (`ProblemDetails`)
- `422`: Semantic or security validation violation (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `DELETE /references/{id}` — `deleteReference`

- **Опис:** Deletes a reference permanently. Automatically dissociates the reference from all collections
without cascade corruption.
- **Теги:** References
- **Трасування SRS:** `REQ-F-008`

**Відповіді:**

- `204`: Reference successfully deleted (no content)
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `GET /collections` — `listCollections`

- **Опис:** Retrieves all thematic project boards created by the user.
- **Теги:** Collections
- **Трасування SRS:** `REQ-F-003`

**Відповіді:**

- `200`: List of collections (array[`CollectionResponseDto`])
- `500`: Unexpected internal server error (`ProblemDetails`)

### `POST /collections` — `createCollection`

- **Опис:** Creates a new project collection board to group references.
- **Теги:** Collections
- **Трасування SRS:** `REQ-F-003`

**Тіло запиту (`application/json`):** `CollectionCreateDto`

**Відповіді:**

- `201`: Collection created (`CollectionResponseDto`)
- `400`: Bad request / malformed syntax (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `GET /collections/{id}` — `getCollectionById`

- **Опис:** Returns collection metadata along with its associated reference IDs.
- **Теги:** Collections
- **Трасування SRS:** `REQ-F-003`

**Відповіді:**

- `200`: Collection details (`CollectionWithReferencesDto`)
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `PUT /collections/{id}` — `updateCollection`

- **Опис:** Rename collection preserving references
- **Теги:** Collections
- **Трасування SRS:** `REQ-F-009`

**Тіло запиту (`application/json`):** `CollectionUpdateDto`

**Відповіді:**

- `200`: Renamed collection (`CollectionWithReferencesDto`)
- `400`: Bad request / malformed syntax (`ProblemDetails`)
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `DELETE /collections/{id}` — `deleteCollection`

- **Опис:** Deletes a collection board. Does NOT delete referenced items from the catalog.
- **Теги:** Collections
- **Трасування SRS:** `REQ-F-003`

**Відповіді:**

- `204`: Collection deleted
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `POST /collections/{id}/references/{ref_id}` — `addReferenceToCollection`

- **Опис:** Associates an existing reference with a collection (N:M relation).
- **Теги:** Collections
- **Трасування SRS:** `REQ-F-003`

**Відповіді:**

- `200`: Reference linked to collection successfully (`CollectionWithReferencesDto`)
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `DELETE /collections/{id}/references/{ref_id}` — `removeReferenceFromCollection`

- **Опис:** Dissociates reference from collection without removing it from global catalog.
- **Теги:** Collections
- **Трасування SRS:** `REQ-F-003`

**Відповіді:**

- `204`: Reference unlinked from collection
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `GET /categories` — `listCategories`

- **Опис:** Retrieves the list of available categories including default 'General'.
- **Теги:** Categories
- **Трасування SRS:** `REQ-F-002`

**Відповіді:**

- `200`: List of category names (array[`CategoryResponseDto`])
- `500`: Unexpected internal server error (`ProblemDetails`)

### `POST /categories` — `createCategory`

- **Опис:** Creates a new user category for high-level classification.
- **Теги:** Categories
- **Трасування SRS:** `REQ-F-002`

**Тіло запиту (`application/json`):** `CategoryCreateDto`

**Відповіді:**

- `201`: Category created (`CategoryResponseDto`)
- `400`: Bad request / malformed syntax (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `DELETE /categories/{name}` — `deleteCategory`

- **Опис:** Removes a custom category. All references formerly belonging to this category are automatically
reassigned to the default 'General' category (0% data loss guarantee).
Attempting to delete 'General' is rejected with HTTP 400.
- **Теги:** Categories
- **Трасування SRS:** `REQ-NF-003`

**Відповіді:**

- `200`: Category removed and references safely migrated (`CategoryMigrationReportDto`)
- `400`: Bad request / malformed syntax (`ProblemDetails`)
- `404`: Requested resource was not found (`ProblemDetails`)
- `500`: Unexpected internal server error (`ProblemDetails`)

### `GET /health` — `getHealthStatus`

- **Опис:** Returns health status, SLA metrics and API metadata.
- **Теги:** System
- **Трасування SRS:** `REQ-NF-001, REQ-NF-005`

**Відповіді:**

- `200`: System operational (`HealthStatusDto`)
- `500`: Unexpected internal server error (`ProblemDetails`)

---

## 3. Схеми даних (DTO)

### `ReferenceResponseDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `id` | string | Так | Unique system generated reference identifier |
| `title` | string | Так | User-assigned reference title |
| `url` | string | Так | Validated web source URL (HTTP/HTTPS only) |
| `image_url` | string | null | Ні | Optional preview image URL |
| `category` | string | Так | Primary classification category (default=`General`) |
| `tags` | array[string] | Так | Normalized tags and facet markers (namespace:value) |
| `notes` | string | Так | Optional personal commentary |
| `created_at` | string | Так | — |

### `ReferenceCreateDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `title` | string | Так | Non-empty reference title (minLength=1, maxLength=255) |
| `url` | string | Так | Source URL adhering strictly to http:// or https:// protocol (pattern=`^https?://`) |
| `image_url` | string | null | Ні | Optional preview image URL adhering strictly to http:// or https:// protocol (pattern=`^https?://`) |
| `category` | string | Ні | Classification category (defaults to 'General' if omitted) (default=`General`) |
| `tags` | array[string] | Ні | List of tags and facet tags to assign |
| `notes` | string | Ні | (default=``) |

### `ReferenceUpdateDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `title` | string | Ні | (minLength=1, maxLength=255) |
| `category` | string | Ні | — |
| `image_url` | string | null | Ні | (pattern=`^https?://`) |
| `tags` | array[string] | Ні | — |
| `notes` | string | Ні | — |

### `ReferenceListResponse`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `items` | array[`ReferenceResponseDto`] | Так | — |
| `total` | integer | Так | — |
| `limit` | integer | Так | — |
| `offset` | integer | Так | — |

### `CollectionResponseDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `id` | string | Так | — |
| `name` | string | Так | — |
| `description` | string | null | Ні | — |
| `reference_count` | integer | Так | — |

### `CollectionCreateDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `name` | string | Так | (minLength=1, maxLength=100) |
| `description` | string | null | Ні | — |

### `CollectionWithReferencesDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `id` | string | Так | — |
| `name` | string | Так | — |
| `description` | string | null | Ні | — |
| `reference_ids` | array[string] | Так | — |

### `CategoryResponseDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `name` | string | Так | — |
| `is_default` | boolean | Так | — |

### `CategoryCreateDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `name` | string | Так | (minLength=1, maxLength=50) |

### `CategoryMigrationReportDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `message` | string | Так | — |
| `reassigned_to` | string | Так | — |
| `affected_references_count` | integer | Так | — |

### `HealthStatusDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `status` | string | Так | — |
| `version` | string | Так | — |
| `service` | string | Так | — |
| `timestamp` | string | Так | — |
| `latency_target_ms` | integer | Ні | — |

### `ProblemDetails`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `type` | string | Так | URI identifier categorizing error type |
| `title` | string | Так | Short human-readable summary of problem |
| `status` | integer | Так | HTTP status code |
| `detail` | string | Так | Specific description of failure instance |
| `code` | string | Так | Machine-readable specific error code |
| `instance` | string | Ні | Specific URI path where error occurred |
| `timestamp` | string | Так | — |
| `invalid_params` | array[`InvalidParam`] | Ні | List of invalid field parameters (if applicable) |

### `InvalidParam`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `name` | string | Так | — |
| `reason` | string | Так | — |

### `CollectionUpdateDto`

| Поле | Тип | Обов'язкове | Опис / обмеження |
|---|---|---|---|
| `name` | string | Так | (minLength=1, maxLength=100, pattern=`\S`) |
