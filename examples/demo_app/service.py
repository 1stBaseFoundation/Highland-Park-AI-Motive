"""HTTP entry point for the rehearsal task service.

The HTTP layer is intentionally thin: request parsing and JSON responses live
here, while all task rules live in :mod:`examples.demo_app.core`.
"""

from __future__ import annotations

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from examples.demo_app.core import (
    InvalidTransitionError,
    NotFoundError,
    TaskStore,
    ValidationError,
)

_MAX_BODY_BYTES = 1_000_000


def _error_payload(message: str) -> dict[str, str]:
    return {"error": message}


def create_handler(store: TaskStore) -> type[BaseHTTPRequestHandler]:
    """Create a request-handler class bound to one task store."""

    class TaskRequestHandler(BaseHTTPRequestHandler):
        """JSON request handler for the rehearsal task service."""

        server_version = "DemoTaskService/0.1"

        def log_message(self, format: str, *args: Any) -> None:
            """Keep test and rehearsal output focused on service messages."""

        def _send_json(self, status: int, payload: object) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any]:
            raw_length = self.headers.get("Content-Length")
            if raw_length is None:
                return {}
            try:
                length = int(raw_length)
            except ValueError as error:
                raise ValidationError("Content-Length must be an integer") from error
            if length < 0:
                raise ValidationError("Content-Length must not be negative")
            if length > _MAX_BODY_BYTES:
                raise ValidationError("request body is too large")
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            try:
                decoded = raw.decode("utf-8")
                payload = json.loads(decoded)
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValidationError("request body must be valid JSON") from error
            if not isinstance(payload, dict):
                raise ValidationError("request body must be a JSON object")
            return payload

        def _handle_errors(self, operation: Any) -> bool:
            try:
                operation()
            except InvalidTransitionError as error:
                self._send_json(400, _error_payload(str(error)))
                return True
            except ValidationError as error:
                self._send_json(400, _error_payload(str(error)))
                return True
            except NotFoundError as error:
                self._send_json(404, _error_payload(str(error)))
                return True
            return False

        def _path_parts(self) -> tuple[str, list[str], dict[str, list[str]]]:
            parsed = urlparse(self.path)
            parts = [part for part in parsed.path.split("/") if part]
            return parsed.path, parts, parse_qs(parsed.query)

        def do_GET(self) -> None:
            """Handle health checks and task reads."""

            def operation() -> None:
                path, parts, query = self._path_parts()
                if path == "/health":
                    self._send_json(200, {"status": "ok"})
                elif parts == ["tasks"]:
                    state_values = query.get("state")
                    state = state_values[0] if state_values else None
                    items = store.list_items(state)
                    self._send_json(200, {"items": [item.to_dict() for item in items]})
                elif len(parts) == 2 and parts[0] == "tasks":
                    self._send_json(200, store.get(parts[1]).to_dict())
                else:
                    self._send_json(404, _error_payload("route not found"))

            self._handle_errors(operation)

        def do_POST(self) -> None:
            """Create a task from a JSON body."""

            def operation() -> None:
                _path, parts, _query = self._path_parts()
                if parts != ["tasks"]:
                    self._send_json(404, _error_payload("route not found"))
                    return
                payload = self._read_json_body()
                if "state" in payload and payload.get("state") != "open":
                    raise ValidationError("new tasks must start in the open state")
                item = store.create(payload.get("title"))
                self._send_json(201, item.to_dict())

            self._handle_errors(operation)

        def _update_task(self) -> None:
            def operation() -> None:
                _path, parts, _query = self._path_parts()
                if len(parts) != 2 or parts[0] != "tasks":
                    self._send_json(404, _error_payload("route not found"))
                    return
                payload = self._read_json_body()
                item = store.update_state(parts[1], payload.get("state"))
                self._send_json(200, item.to_dict())

            self._handle_errors(operation)

        def do_PATCH(self) -> None:
            """Update a task state from a JSON body."""

            self._update_task()

        def do_PUT(self) -> None:
            """Update a task state from a JSON body."""

            self._update_task()

        def do_DELETE(self) -> None:
            """Delete one task."""

            def operation() -> None:
                _path, parts, _query = self._path_parts()
                if len(parts) != 2 or parts[0] != "tasks":
                    self._send_json(404, _error_payload("route not found"))
                    return
                item = store.delete(parts[1])
                self._send_json(200, {"deleted": item.to_dict()})

            self._handle_errors(operation)

    return TaskRequestHandler


def create_server(host: str, port: int, db_path: str | Path) -> ThreadingHTTPServer:
    """Create the HTTP server for one SQLite task store."""

    store = TaskStore(db_path)
    handler = create_handler(store)
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse service command-line arguments."""

    parser = argparse.ArgumentParser(description="Run the rehearsal task service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument(
        "--db-path",
        default=os.getenv("DEMO_DB_PATH", "examples/demo-app/data/tasks.db"),
        help="SQLite database path",
    )
    return parser.parse_args(argv)


def run_server(args: argparse.Namespace) -> None:
    """Start the service and serve until interrupted."""

    server = create_server(args.host, args.port, args.db_path)
    actual_host, actual_port = server.server_address[:2]
    print(f"demo task service listening on http://{actual_host}:{actual_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("demo task service stopped")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    """Run the rehearsal service from the command line."""

    args = parse_args(argv)
    run_server(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
