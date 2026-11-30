"""Domain models for the Design Reference Catalog system.

Implements the core entities (``Reference``, ``Collection``, ``Catalog``),
tag normalization, facet matching, conjunctive filtering, full-text search,
URL scheme sanitization, and category fallback integrity rules.

Traceability:
    REQ-F-001..008, REQ-NF-001, REQ-NF-003, REQ-NF-004, REQ-NF-005.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Set


class ValidationError(ValueError):
    """Raised when domain invariants or URL security rules are violated.

    Traceability:
        REQ-F-001, REQ-NF-004, AC-F-001.2, AC-F-001.3, AC-NF-004.1.
    """


@dataclass
class Reference:
    """Domain entity representing a saved visual design reference.

    Attributes:
        id: Unique identifier of the reference.
        title: Non-empty human-readable title of the design reference.
        url: Primary source URL using ``http://`` or ``https://``.
        image_url: Optional preview image URL using ``http://`` or ``https://``.
        category: Mutually exclusive top-level category (defaults to ``"General"``).
        created_at: Creation timestamp of the reference.
        notes: Free-form designer notes associated with the reference.
        tags: Normalized lowercase tags and ``namespace:value`` facet tags.

    Traceability:
        REQ-F-001, REQ-F-002, REQ-F-004, REQ-F-007.
    """

    id: str
    title: str
    url: str
    image_url: Optional[str] = None
    category: str = "General"
    created_at: datetime = field(default_factory=datetime.now)
    notes: str = ""
    tags: Set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        """Validate entity invariants and normalize initial tags after construction."""
        self.validate()
        self.tags = {self._normalize_tag(t) for t in self.tags if t and t.strip()}

    @staticmethod
    def _normalize_tag(tag: str) -> str:
        """Normalize a raw tag string to lowercase without whitespace or leading ``#``."""
        tag = tag.strip().lower()
        if tag.startswith("#"):
            tag = tag[1:]
        return tag

    def validate(self) -> None:
        """Validate integrity and URL security constraints for the reference.

        Rejects empty ``title`` or ``url`` values as well as any URL scheme other
        than ``http://`` and ``https://`` to prevent Stored XSS injections.

        Raises:
            ValidationError: If ``title`` or ``url`` is empty, or if ``url`` /
                ``image_url`` uses an unpermitted protocol scheme.

        Traceability:
            REQ-F-001, REQ-NF-004, AC-F-001.2, AC-F-001.3, AC-NF-004.1.
        """
        if not self.title or not self.title.strip():
            raise ValidationError("Title cannot be empty.")

        if not self.url or not self.url.strip():
            raise ValidationError("URL cannot be empty.")

        url_lower = self.url.strip().lower()
        if not (url_lower.startswith("http://") or url_lower.startswith("https://")):
            raise ValidationError(
                "Invalid URL scheme. Only 'http://' and 'https://' are permitted."
            )

        if self.image_url:
            img_lower = self.image_url.strip().lower()
            if not (img_lower.startswith("http://") or img_lower.startswith("https://")):
                raise ValidationError(
                    "Invalid Image URL scheme. Only 'http://' and 'https://' are permitted."
                )

    def add_tag(self, tag: str) -> None:
        """Normalize and attach a flat tag or ``namespace:value`` facet tag.

        Args:
            tag: Raw tag or facet string. Whitespace-only strings are ignored.

        Traceability:
            REQ-F-004, AC-F-004.1, AC-F-004.2.
        """
        normalized = self._normalize_tag(tag)
        if normalized:
            self.tags.add(normalized)

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the reference if present.

        Args:
            tag: Raw or normalized tag string to discard.

        Traceability:
            REQ-F-004.
        """
        normalized = self._normalize_tag(tag)
        self.tags.discard(normalized)

    def matches_tag(self, query_tag: str) -> bool:
        """Check membership of a single tag or facet tag in O(1) time.

        Args:
            query_tag: Raw tag or facet string to normalize and look up.

        Returns:
            ``True`` if the normalized tag is attached to this reference, else ``False``.

        Traceability:
            REQ-F-004, REQ-F-005.
        """
        query = self._normalize_tag(query_tag)
        return query in self.tags

    def has_facet(self, namespace: str, value: Optional[str] = None) -> bool:
        """Check whether the reference has a facet tag for a namespace.

        Args:
            namespace: Facet namespace prefix before the colon (e.g., ``"style"``).
            value: Optional exact facet value after the colon (e.g., ``"minimalism"``).
                When omitted, matches any tag beginning with ``"<namespace>:"``.

        Returns:
            ``True`` if a matching facet tag exists, otherwise ``False``.

        Traceability:
            REQ-F-004, AC-F-004.2, SCN-04.
        """
        ns = namespace.strip().lower()
        if value is None:
            prefix = f"{ns}:"
            return any(t.startswith(prefix) for t in self.tags)

        target = f"{ns}:{value.strip().lower()}"
        return target in self.tags


@dataclass
class Collection:
    """Project board grouping references in a many-to-many (N:M) relationship.

    Attributes:
        id: Unique identifier of the collection.
        name: Human-readable board name.
        reference_ids: Set of ``Reference.id`` values linked to this collection.

    Traceability:
        REQ-F-003, REQ-F-009, ADD-001.
    """

    id: str
    name: str
    reference_ids: Set[str] = field(default_factory=set)

    def add_reference(self, ref_id: str) -> None:
        """Link a reference identifier to this collection idempotently.

        Args:
            ref_id: Identifier of an existing ``Reference``.

        Traceability:
            REQ-F-003, AC-F-003.1.
        """
        self.reference_ids.add(ref_id)

    def remove_reference(self, ref_id: str) -> None:
        """Unlink a reference identifier from this collection without deleting the reference.

        Args:
            ref_id: Identifier of the ``Reference`` to unlink.

        Traceability:
            REQ-F-003, AC-F-003.2.
        """
        self.reference_ids.discard(ref_id)


class Catalog:
    """In-memory catalog aggregate managing references, collections, and categories.

    Attributes:
        references: Mapping from reference ID to ``Reference`` instance.
        collections: Mapping from collection ID to ``Collection`` instance.
        categories: Set of registered category names (always includes ``"General"``).

    Traceability:
        REQ-F-001..008, REQ-NF-001, REQ-NF-003.
    """

    def __init__(self) -> None:
        """Initialize an empty catalog with the default system categories."""
        self.references: Dict[str, Reference] = {}
        self.collections: Dict[str, Collection] = {}
        self.categories: Set[str] = {
            "General",
            "UI/UX",
            "Branding",
            "3D",
            "Typography",
            "Motion",
        }

    def add_reference(self, ref: Reference) -> None:
        """Validate and insert or replace a reference in the catalog.

        Also registers ``ref.category`` in ``self.categories`` if not yet present.

        Args:
            ref: ``Reference`` entity to validate and store.

        Raises:
            ValidationError: If ``ref.validate()`` rejects the entity state.

        Traceability:
            REQ-F-001, REQ-F-002, SRS 6.2.
        """
        ref.validate()
        self.references[ref.id] = ref
        if ref.category not in self.categories:
            self.categories.add(ref.category)

    def remove_reference(self, ref_id: str) -> Optional[Reference]:
        """Remove a reference from the catalog and clean up all collection links.

        Args:
            ref_id: Unique identifier of the reference to remove.

        Returns:
            Removed ``Reference`` instance, or ``None`` if ``ref_id`` was absent.

        Traceability:
            REQ-F-008, AC-F-008.2, SCN-07.
        """
        ref = self.references.pop(ref_id, None)
        if ref:
            for collection in self.collections.values():
                collection.remove_reference(ref_id)
        return ref

    def filter_by_tags(self, tags: Set[str]) -> List[Reference]:
        """Filter references using conjunctive (AND) tag matching.

        Args:
            tags: Set of raw tag or facet strings. Empty or whitespace-only entries
                are ignored; if no valid tags remain, all references are returned.

        Returns:
            List of ``Reference`` objects containing every normalized query tag.

        Traceability:
            REQ-F-005, AC-F-005.1, AC-F-005.2, REQ-NF-001, SRS 6.2.
        """
        if not tags:
            return list(self.references.values())

        normalized_query = {Reference._normalize_tag(t) for t in tags if t.strip()}
        if not normalized_query:
            return list(self.references.values())

        return [
            ref for ref in self.references.values() if normalized_query.issubset(ref.tags)
        ]

    def search(self, query: str) -> List[Reference]:
        """Perform case-insensitive substring search across title, notes, and tags.

        Args:
            query: Search string. Blank strings return the full reference list.

        Returns:
            List of ``Reference`` objects matching the query substring.

        Traceability:
            REQ-F-006, AC-F-006.1, AC-F-006.2, REQ-NF-001, SRS 6.2.
        """
        q = query.strip().lower()
        if not q:
            return list(self.references.values())

        results = []
        for ref in self.references.values():
            if (
                q in ref.title.lower()
                or q in ref.notes.lower()
                or any(q in t for t in ref.tags)
            ):
                results.append(ref)
        return results

    def remove_category(self, category_name: str) -> None:
        """Delete a non-default category and reassign its references to ``"General"``.

        Guarantees zero data loss: the protected ``"General"`` category cannot be
        removed, and references in the removed category retain all tags and notes.

        Args:
            category_name: Exact name of the category to remove.

        Traceability:
            REQ-NF-003, AC-NF-003.1, SCN-05, SRS 6.2.
        """
        if category_name == "General":
            return

        self.categories.discard(category_name)
        for ref in self.references.values():
            if ref.category == category_name:
                ref.category = "General"
