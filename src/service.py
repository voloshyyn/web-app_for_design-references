"""Application operations independent of HTTP transport and presentation.

Implements request DTO validation, copy-on-write transactional persistence,
and OpenAPI ``operationId`` dispatch for references, collections, categories,
and health status checks.

Traceability:
    REQ-F-001..009, REQ-NF-001, REQ-NF-003, REQ-NF-004, ADD-001.
"""

from copy import deepcopy
from datetime import datetime, timezone
from urllib.parse import urlsplit
from uuid import uuid4

from src.audit import timestamp
from src.models import Collection, Reference
from src.repository import reference_dto


class ApiError(Exception):
    """Domain or request validation error mapped to RFC 7807 Problem Details.

    Attributes:
        status: HTTP status code (e.g., ``400``, ``404``, ``422``).
        code: Machine-readable error code (e.g., ``"VALIDATION_FAILED"``).
        detail: Human-readable explanation of the failure.
    """

    def __init__(self, status: int, code: str, detail: str) -> None:
        """Initialize an ``ApiError`` with HTTP status, error code, and detail.

        Args:
            status: HTTP status code associated with the error.
            code: Machine-readable error identifier defined in OpenAPI.
            detail: Clear diagnostic message safe to expose to API callers.
        """
        super().__init__(detail)
        self.status, self.code, self.detail = status, code, detail


def invalid(detail: str) -> None:
    """Raise a standardized HTTP 400 ``VALIDATION_FAILED`` error.

    Args:
        detail: Validation failure description.

    Raises:
        ApiError: Always raised with status ``400`` and code ``"VALIDATION_FAILED"``.
    """
    raise ApiError(400, "VALIDATION_FAILED", detail)


def text_field(
    body: dict,
    name: str,
    maximum: int | None = None,
    required: bool = False,
    nullable: bool = False,
) -> None:
    """Validate an optional or required string field inside a JSON request body.

    Args:
        body: Parsed JSON object representing the request payload.
        name: Field key to inspect in ``body``.
        maximum: Optional inclusive maximum character length.
        required: If ``True``, the field must be present and non-blank.
        nullable: If ``True``, explicit ``None`` values are permitted.

    Raises:
        ApiError: With status ``400`` if the field is missing when required,
            has a non-string type, is blank when required, or exceeds ``maximum``.
    """
    if name not in body:
        if required:
            invalid(f"{name} is required.")
        return
    value = body[name]
    if value is None and nullable:
        return
    if not isinstance(value, str):
        invalid(f"{name} must be a string.")
    if required and not value.strip():
        invalid(f"{name} cannot be empty.")
    if maximum and len(value) > maximum:
        invalid(f"{name} exceeds {maximum} characters.")


def validate_reference(body: dict, create: bool) -> None:
    """Validate a reference creation or update payload against OpenAPI and security rules.

    Enforces ``title`` length (<= 255), ``http://``/``https://`` scheme allowlisting
    (returning HTTP 422 ``UNSAFE_URL_PROTOCOL`` on unsafe schemes), valid absolute
    HTTP URL structure, and string-array typing for ``tags``.

    Args:
        body: Request JSON object for ``createReference`` or ``updateReference``.
        create: ``True`` for ``POST /references`` (requires ``title`` and ``url``);
            ``False`` for ``PUT /references/{id}``.

    Raises:
        ApiError: With status ``400`` on structural/type violations or ``422``
            on unpermitted URL schemes (such as ``javascript:`` or ``data:``).

    Traceability:
        REQ-F-001, REQ-F-008, REQ-NF-004, AC-NF-004.1.
    """
    text_field(body, "title", 255, required=create or "title" in body)
    text_field(body, "category")
    text_field(body, "notes")
    for name in (("url", "image_url") if create else ("image_url",)):
        text_field(body, name, required=name == "url", nullable=name == "image_url")
        value = body.get(name)
        if value is None:
            continue
        if not value.strip():
            invalid(f"{name} cannot be empty.")
        if not value.startswith(("http://", "https://")):
            raise ApiError(
                422,
                "UNSAFE_URL_PROTOCOL",
                "Only http:// and https:// are permitted.",
            )
        try:
            parsed = urlsplit(value)
            if not parsed.hostname or any(c.isspace() for c in value):
                invalid(f"{name} must be an absolute HTTP URL.")
            _ = parsed.port  # Triggers ValueError on out-of-range or malformed ports.
        except ValueError as err:
            raise ApiError(400, "VALIDATION_FAILED", f"{name} is malformed.") from err
    if "tags" in body and (
        not isinstance(body["tags"], list)
        or any(not isinstance(t, str) for t in body["tags"])
    ):
        invalid("tags must be an array of strings.")


def collection_name(body: dict) -> str:
    """Validate and extract a collection board name (1..100 non-blank characters).

    Args:
        body: Request JSON object containing the ``name`` field.

    Returns:
        Validated collection name string.

    Raises:
        ApiError: With status ``400`` if ``name`` is missing, blank, non-string,
            or longer than 100 characters.

    Traceability:
        REQ-F-003, REQ-F-009, AC-F-009.2, ADD-001.
    """
    text_field(body, "name", 100, required=True)
    return body["name"]


class Service:
    """Application service orchestrating catalog operations and copy-on-write transactions.

    Attributes:
        version: API contract version exposed via ``getHealthStatus``.
        repository: Persistence repository used to load and save catalog state.
        catalog: Active in-memory ``Catalog`` aggregate.
        descriptions: Mapping from collection ID to optional description text.

    Traceability:
        REQ-F-001..009, REQ-NF-003, ADD-001.
    """

    def __init__(self, repository: object) -> None:
        """Load initial catalog state and collection descriptions from ``repository``.

        Args:
            repository: Storage adapter implementing ``load()`` and ``save()``.
        """
        self.version = "1.0.0"
        self.repository = repository
        self.catalog, self.descriptions = repository.load()

    def collection(self, identifier: str, detailed: bool = True) -> dict:
        """Serialize a collection to its summary or detailed DTO representation.

        Args:
            identifier: Unique collection ID.
            detailed: When ``True``, includes sorted ``reference_ids``; otherwise
                includes ``reference_count``.

        Returns:
            Dictionary matching ``CollectionWithReferencesDto`` or ``CollectionResponseDto``.

        Raises:
            ApiError: With status ``404`` if ``identifier`` does not exist.
        """
        collection = self.get(self.catalog.collections, identifier)
        result = {
            "id": collection.id,
            "name": collection.name,
            "description": self.descriptions.get(collection.id),
        }
        result.update(
            {"reference_ids": sorted(collection.reference_ids)}
            if detailed
            else {"reference_count": len(collection.reference_ids)}
        )
        return result

    @staticmethod
    def get(mapping: dict, identifier: str) -> object:
        """Fetch an entity by identifier or raise HTTP 404 ``RESOURCE_NOT_FOUND``.

        Args:
            mapping: Dictionary storing domain entities keyed by identifier.
            identifier: Target entity key.

        Returns:
            Entity stored under ``identifier``.

        Raises:
            ApiError: With status ``404`` if ``identifier`` is not found.
        """
        if identifier not in mapping:
            raise ApiError(404, "RESOURCE_NOT_FOUND", "Requested resource does not exist.")
        return mapping[identifier]

    def execute(self, operation: str, params: dict, query: dict, body: dict) -> tuple[int, object]:
        """Execute an OpenAPI operation inside a copy-on-write persistence boundary.

        Read-only operations run directly without disk writes. Mutating operations
        snapshot ``catalog`` and ``descriptions`` before dispatch, persist via
        ``repository.save()``, and roll back in-memory state if any exception occurs.

        Args:
            operation: OpenAPI ``operationId`` string.
            params: Path parameters extracted from the matched route.
            query: Parsed query-string parameters (last value per key).
            body: Parsed JSON request body dictionary.

        Returns:
            Tuple ``(http_status, response_payload)`` where ``response_payload``
            is ``None`` for HTTP 204 responses.

        Raises:
            ApiError: For expected domain, validation, or lookup errors.
            OSError: If repository persistence fails (after in-memory rollback).
        """
        read_only = operation in {
            "getHealthStatus",
            "listReferences",
            "getReferenceById",
            "listCollections",
            "getCollectionById",
            "listCategories",
        }
        if read_only:
            return self.dispatch(operation, params, query, body)
        before = deepcopy((self.catalog, self.descriptions))
        try:
            result = self.dispatch(operation, params, query, body)
            self.repository.save(self.catalog, self.descriptions)
            return result
        except Exception:
            self.catalog, self.descriptions = before
            raise

    def dispatch(
        self, operation: str, params: dict, query: dict, body: dict
    ) -> tuple[int, object]:
        """Route a validated OpenAPI ``operationId`` to its domain/application handler.

        Args:
            operation: OpenAPI ``operationId`` (16 supported operations in v1.1.0).
            params: Route path parameter dictionary (e.g., ``id``, ``ref_id``, ``name``).
            query: Query parameter dictionary (e.g., ``tags``, ``q``, ``category``,
                ``limit``, ``offset``).
            body: JSON object request payload.

        Returns:
            Tuple ``(http_status, response_payload)``.

        Raises:
            ApiError: On validation errors (400/422), missing resources (404),
                or unknown operations.
        """
        catalog = self.catalog
        identifier = params.get("id")
        if operation == "getHealthStatus":
            return 200, {
                "status": "healthy",
                "version": self.version,
                "service": "design-reference-catalog-api",
                "timestamp": timestamp(),
                "latency_target_ms": 50,
            }
        if operation == "listReferences":
            try:
                limit = int(query.get("limit", "50"))
                offset = int(query.get("offset", "0"))
            except ValueError as err:
                raise ApiError(
                    400, "VALIDATION_FAILED", "limit and offset must be integers."
                ) from err
            if not 1 <= limit <= 100 or offset < 0:
                invalid("limit must be 1..100; offset must be non-negative.")
            refs = catalog.filter_by_tags(set(query.get("tags", "").split(",")))
            matches = {r.id for r in catalog.search(query.get("q", ""))}
            refs = [
                r
                for r in refs
                if r.id in matches
                and ("category" not in query or r.category == query["category"])
            ]
            return 200, {
                "items": [reference_dto(r) for r in refs[offset : offset + limit]],
                "total": len(refs),
                "limit": limit,
                "offset": offset,
            }
        if operation == "createReference":
            validate_reference(body, True)
            fields = {
                k: v
                for k, v in body.items()
                if k in {"title", "url", "image_url", "category", "tags", "notes"}
            }
            reference = Reference(
                id=uuid4().hex,
                created_at=datetime.now(timezone.utc),
                **fields,
            )
            catalog.add_reference(reference)
            return 201, reference_dto(reference)
        if operation in {"getReferenceById", "updateReference", "deleteReference"}:
            reference = self.get(catalog.references, identifier)
            if operation == "deleteReference":
                catalog.remove_reference(identifier)
                return 204, None
            if operation == "updateReference":
                validate_reference(body, False)
                fields = {
                    k: v
                    for k, v in body.items()
                    if k in {"title", "image_url", "category", "tags", "notes"}
                }
                data = vars(reference).copy()
                data.update(fields)
                reference = Reference(**data)
                catalog.add_reference(reference)
            return 200, reference_dto(reference)
        if operation == "listCollections":
            return 200, [self.collection(i, False) for i in catalog.collections]
        if operation == "createCollection":
            name = collection_name(body)
            text_field(body, "description", nullable=True)
            collection = Collection(id=uuid4().hex, name=name)
            catalog.collections[collection.id] = collection
            self.descriptions[collection.id] = body.get("description")
            return 201, self.collection(collection.id, False)
        if operation == "updateCollection":
            collection = self.get(catalog.collections, identifier)
            collection.name = collection_name(body)
            return 200, self.collection(identifier)
        if operation in {
            "getCollectionById",
            "deleteCollection",
            "addReferenceToCollection",
            "removeReferenceFromCollection",
        }:
            collection = self.get(catalog.collections, identifier)
            if operation == "getCollectionById":
                return 200, self.collection(identifier)
            if operation == "deleteCollection":
                del catalog.collections[identifier]
                self.descriptions.pop(identifier, None)
                return 204, None
            ref_id = params["ref_id"]
            self.get(catalog.references, ref_id)
            if operation == "addReferenceToCollection":
                collection.add_reference(ref_id)
                return 200, self.collection(identifier)
            collection.remove_reference(ref_id)
            return 204, None
        if operation == "listCategories":
            return 200, [
                {"name": name, "is_default": name == "General"}
                for name in sorted(catalog.categories)
            ]
        if operation == "createCategory":
            text_field(body, "name", 50, required=True)
            if body["name"] in catalog.categories:
                raise ApiError(400, "CATEGORY_EXISTS", "Category already exists.")
            catalog.categories.add(body["name"])
            return 201, {"name": body["name"], "is_default": False}
        if operation == "deleteCategory":
            name = params["name"]
            if name == "General":
                raise ApiError(400, "PROTECTED_RESOURCE", "General cannot be deleted.")
            if name not in catalog.categories:
                raise ApiError(404, "CATEGORY_NOT_FOUND", "Category does not exist.")
            count = sum(r.category == name for r in catalog.references.values())
            catalog.remove_category(name)
            return 200, {
                "message": f"Category '{name}' removed successfully.",
                "reassigned_to": "General",
                "affected_references_count": count,
            }
        raise ApiError(404, "RESOURCE_NOT_FOUND", "Unknown operation.")
