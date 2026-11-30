"""Contract-driven WSGI routing for the Design Reference Catalog REST API.

Runtime uses only the Python standard library. Routes, HTTP methods, and
``operationId`` bindings are compiled dynamically from ``spec/openapi.json``.

Traceability:
    REQ-F-001..009, REQ-NF-004, REQ-NF-005, ADD-001.
"""

import argparse
import json
import re
import time
from http import HTTPStatus
from pathlib import Path
from threading import RLock
from urllib.parse import parse_qs
from uuid import uuid4
from wsgiref.simple_server import make_server

from src.audit import Audit, timestamp
from src.repository import Repository
from src.service import ApiError, Service

ROOT = Path(__file__).resolve().parents[1]


def problem(status: int, code: str, detail: str, path: str) -> dict:
    """Build an RFC 7807 Problem Details payload for expected and unexpected errors.

    Args:
        status: HTTP status code.
        code: Machine-readable application error code.
        detail: Diagnostic error message safe for client display.
        path: Request path that triggered the error.

    Returns:
        Dictionary conforming to the ``ProblemDetails`` OpenAPI schema.
    """
    return {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": detail,
        "code": code,
        "timestamp": timestamp(),
        "instance": path,
    }


class Application:
    """Thread-safe WSGI application routing requests against ``spec/openapi.json``.

    Attributes:
        service: Application ``Service`` instance executing catalog operations.
        audit: Structured JSONL ``Audit`` logger.
        lock: Re-entrant lock serializing request processing and persistence.
        contract: Parsed OpenAPI 3.0.3 contract loaded from ``spec/openapi.json``.
        routes: List of compiled ``(method, regex, operation_dict)`` route tuples.
    """

    def __init__(self, data_path: str | Path, log_path: str | Path) -> None:
        """Initialize the WSGI application, compile OpenAPI routes, and log startup.

        Args:
            data_path: Filesystem path to the JSON catalog store.
            log_path: Filesystem path to the JSONL audit log.
        """
        self.service = Service(Repository(data_path))
        self.audit = Audit(log_path)
        self.lock = RLock()
        self.contract = json.loads((ROOT / "spec/openapi.json").read_text(encoding="utf-8"))
        self.service.version = self.contract["info"]["version"]
        self.routes = []
        for path, methods in self.contract["paths"].items():
            pattern = re.sub(
                r"\{(\w+)\}",
                lambda m: "(?P<" + m[1] + ">" + (".+" if m[1] == "name" else "[^/]+") + ")",
                path,
            )
            for method, operation in methods.items():
                if method in {"get", "post", "put", "delete"}:
                    compiled = re.compile("^/api/v1" + pattern + "$")
                    self.routes.append((method.upper(), compiled, operation))
        self.audit.write("startup", version=self.contract["info"]["version"])

    def __call__(self, environ: dict, start_response: object) -> list[bytes]:
        """Handle a single WSGI HTTP request and emit a structured audit record.

        Enforces UTF-8 path decoding, 1 MiB JSON object request body limits,
        HTML-safe JSON character escaping (``<``, ``>``, ``&``), security headers,
        and RFC 7807 error formatting.

        Args:
            environ: PEP 3333 WSGI environment mapping.
            start_response: PEP 3333 response header callback.

        Returns:
            Single-element list containing the UTF-8 encoded response body bytes.
        """
        started = time.perf_counter()
        request_id = uuid4().hex
        method = environ["REQUEST_METHOD"]
        path = "/"
        operation_id = "unmatched"
        with self.lock:
            try:
                try:
                    path = environ.get("PATH_INFO", "").encode("latin-1").decode("utf-8")
                except UnicodeError as err:
                    raise ApiError(
                        400, "MALFORMED_REQUEST", "Path must contain valid UTF-8."
                    ) from err
                route = next(
                    (
                        (p.match(path), o)
                        for m, p, o in self.routes
                        if m == method and p.match(path)
                    ),
                    None,
                )
                if route is None:
                    raise ApiError(404, "RESOURCE_NOT_FOUND", "Route does not exist.")
                match, operation = route
                operation_id = operation["operationId"]
                body = {}
                if "requestBody" in operation:
                    try:
                        length = int(environ.get("CONTENT_LENGTH") or 0)
                        if length < 1 or length > 1048576:
                            raise ValueError("Invalid body size")
                        body = json.loads(environ["wsgi.input"].read(length))
                        if not isinstance(body, dict):
                            raise ValueError("Object expected")
                    except (ValueError, UnicodeError) as err:
                        raise ApiError(
                            400,
                            "MALFORMED_REQUEST",
                            "Expected a JSON object (max 1 MiB).",
                        ) from err
                raw_qs = environ.get("QUERY_STRING", "")
                query = {
                    k: v[-1] for k, v in parse_qs(raw_qs, keep_blank_values=True).items()
                }
                status, payload = self.service.execute(
                    operation_id, match.groupdict(), query, body
                )
            except ApiError as error:
                status = error.status
                payload = problem(status, error.code, error.detail, path)
            except Exception as error:
                status = 500
                self.audit.write("error", request_id=request_id, error_type=type(error).__name__)
                payload = problem(500, "INTERNAL_ERROR", "An unexpected error occurred.", path)
            # Escape HTML-sensitive characters in JSON without altering decoded values.
            encoded = (
                b""
                if status == 204
                else json.dumps(payload, ensure_ascii=True)
                .replace("<", "\\u003c")
                .replace(">", "\\u003e")
                .replace("&", "\\u0026")
                .encode("utf-8")
            )
            duration_ms = round((time.perf_counter() - started) * 1000, 3)
            self.audit.write(
                "request",
                request_id=request_id,
                method=method,
                operation=operation_id,
                status=status,
                duration_ms=duration_ms,
            )
        media = "application/problem+json" if status >= 400 else "application/json"
        start_response(
            f"{status} {HTTPStatus(status).phrase}",
            [
                ("Content-Type", media + "; charset=utf-8"),
                ("Content-Length", str(len(encoded))),
                ("X-Request-ID", request_id),
                ("X-Content-Type-Options", "nosniff"),
            ],
        )
        return [encoded]


def create_app(
    data_path: str | Path = ROOT / "data/catalog.json",
    log_path: str | Path = ROOT / "logs/runtime/api.jsonl",
) -> Application:
    """Create a configured WSGI ``Application`` instance.

    Args:
        data_path: Path to the JSON catalog file.
        log_path: Path to the JSONL audit log file.

    Returns:
        Initialized ``Application`` ready for WSGI hosting or testing.
    """
    return Application(data_path, log_path)


def main() -> None:
    """Parse CLI arguments and run the local development WSGI HTTP server."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    app = create_app()
    with make_server("127.0.0.1", args.port, app) as server:
        print(f"API: http://127.0.0.1:{args.port}/api/v1/health", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            app.audit.write("shutdown")


if __name__ == "__main__":
    main()
