"""Local JSON persistence for the Design Reference Catalog.

Provides atomic file replacement via temporary files and ``os.replace`` so that
failed writes never corrupt or truncate an existing catalog store.

Traceability:
    SRS 3.1, SRS 6.3, REQ-NF-003.
"""

import json
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from src.models import Catalog, Collection, Reference


def reference_dto(ref: Reference) -> dict:
    """Serialize a ``Reference`` entity into an OpenAPI-compatible dictionary.

    Args:
        ref: Domain ``Reference`` instance to convert.

    Returns:
        Dictionary matching ``ReferenceResponseDto`` with sorted ``tags`` and
        ISO-8601 formatted ``created_at``.

    Traceability:
        REQ-F-001, REQ-F-007, SRS 6.3.
    """
    result = asdict(ref)
    result["tags"] = sorted(ref.tags)
    result["created_at"] = ref.created_at.isoformat()
    return result


class Repository:
    """File-backed JSON repository managing atomic catalog load and save operations.

    Attributes:
        path: Filesystem path to the JSON catalog store.

    Traceability:
        SRS 3.1, SRS 6.3, REQ-NF-003.
    """

    def __init__(self, path: str | Path) -> None:
        """Initialize the repository for a target JSON file path.

        Args:
            path: Path to the catalog JSON file (created on first ``save()`` if absent).
        """
        self.path = Path(path)

    def load(self) -> tuple[Catalog, dict[str, str | None]]:
        """Load catalog entities and collection descriptions from the JSON store.

        If ``self.path`` does not exist yet, returns a fresh default ``Catalog``
        and an empty descriptions mapping. Corrupt JSON files raise an exception
        and are never overwritten.

        Returns:
            Tuple ``(catalog, descriptions)`` where ``descriptions`` maps
            collection IDs to optional description strings.

        Raises:
            ValueError: If the existing file contains malformed JSON or invalid data.
            KeyError: If required top-level keys are missing from the JSON payload.
            ValidationError: If any deserialized ``Reference`` fails validation.

        Traceability:
            SRS 3.1, REQ-NF-003.
        """
        catalog = Catalog()
        descriptions: dict[str, str | None] = {}
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            catalog.categories = set(data["categories"])
            for value in data["references"]:
                value["created_at"] = datetime.fromisoformat(value["created_at"])
                catalog.add_reference(Reference(**value))
            for value in data["collections"]:
                descriptions[value["id"]] = value.pop("description", None)
                value["reference_ids"] = set(value["reference_ids"])
                catalog.collections[value["id"]] = Collection(**value)
        return catalog, descriptions

    def save(self, catalog: Catalog, descriptions: dict[str, str | None]) -> None:
        """Atomically persist the catalog state and collection descriptions to disk.

        Writes to a sibling temporary file, flushes and calls ``os.fsync()``,
        then replaces ``self.path`` via ``os.replace()``. Cleans up any leftover
        temporary file if writing or replacing fails.

        Args:
            catalog: Current in-memory ``Catalog`` aggregate to serialize.
            descriptions: Mapping of collection IDs to optional description strings.

        Raises:
            OSError: If directory creation, file write, sync, or atomic replace fails.

        Traceability:
            SRS 3.1, REQ-NF-003, ADD-001.
        """
        data = {
            "categories": sorted(catalog.categories),
            "references": [reference_dto(r) for r in catalog.references.values()],
            "collections": [
                {
                    "id": c.id,
                    "name": c.name,
                    "reference_ids": sorted(c.reference_ids),
                    "description": descriptions.get(c.id),
                }
                for c in catalog.collections.values()
            ],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.path.parent,
                delete=False,
                suffix=".tmp",
            ) as stream:
                temporary = Path(stream.name)
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
