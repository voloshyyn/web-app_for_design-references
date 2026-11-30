"""Structured JSONL action audit logging.

Records lifecycle events, HTTP request metadata, and error classifications
without persisting request bodies, query strings, or user notes.

Traceability:
    REQ-F-009 (AC-F-009.5), REQ-NF-005.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock


def timestamp() -> str:
    """Return the current UTC timestamp in ISO-8601 format.

    Returns:
        ISO-8601 formatted UTC timestamp string.
    """
    return datetime.now(timezone.utc).isoformat()


class Audit:
    """Thread-safe append-only JSONL audit logger.

    Attributes:
        path: Filesystem path to the JSONL audit log file.
        lock: Mutual-exclusion lock serializing concurrent line appends.

    Traceability:
        AC-F-009.5, REQ-NF-005.
    """

    def __init__(self, path: str | Path) -> None:
        """Initialize the audit logger and ensure the target log directory exists.

        Args:
            path: Target path for the append-only ``.jsonl`` audit file.
        """
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = Lock()

    def write(self, event: str, **fields: object) -> None:
        """Append a single structured JSON record to the audit log.

        Contract:
            Callers must pass only operational metadata (such as ``request_id``,
            ``method``, ``operation``, ``status``, ``duration_ms``, or ``error_type``)
            and never raw request bodies, query values, or personal notes.

        Args:
            event: Event category identifier (e.g., ``"startup"``, ``"request"``,
                ``"error"``, ``"shutdown"``).
            **fields: Additional JSON-serializable metadata fields for the event.
        """
        with self.lock, self.path.open("a", encoding="utf-8") as stream:
            record = {"timestamp": timestamp(), "event": event, **fields}
            stream.write(json.dumps(record) + "\n")
