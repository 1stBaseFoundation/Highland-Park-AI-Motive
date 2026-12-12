"""HTTP behaviour tests for the rehearsal service (loopback only)."""

from __future__ import annotations

import http.client
import json
import runpy
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from examples.demo_app import service
from examples.demo_app.service import create_server, parse_args, run_server


@pytest.fixture
def base_url(tmp_path: Path) -> Iterator[str]:
    server = create_server("127.0.0.1", 0, tmp_path / "tasks.db")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def request(
    base_url: str,
    method: str,
    path: str,
    payload: object | None = None,
    *,
    raw_body: bytes | None = None,
) -> tuple[int, dict[str, Any]]:
    data = raw_body
    headers = {"Content-Type": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def test_health_and_crud_flow(base_url: str) -> None:
    status, health = request(base_url, "GET", "/health")
    assert status == 200
    assert health == {"status": "ok"}

    status, created = request(
        base_url,
        "POST",
        "/tasks",
        {"title": "Exercise the HTTP layer"},
    )
    assert status == 201
    task_id = created["id"]
    assert created["state"] == "open"

    status, fetched = request(base_url, "GET", f"/tasks/{task_id}")
    assert status == 200
    assert fetched["id"] == task_id

    status, listing = request(base_url, "GET", "/tasks?state=open")
    assert status == 200
    assert [item["id"] for item in listing["items"]] == [task_id]

    status, updated = request(
        base_url,
        "PATCH",
        f"/tasks/{task_id}",
        {"state": "doing"},
    )
    assert status == 200
    assert updated["state"] == "doing"

    status, updated = request(
        base_url,
        "PUT",
        f"/tasks/{task_id}",
        {"state": "done"},
    )
    assert status == 200
    assert updated["state"] == "done"

    status, deleted = request(base_url, "DELETE", f"/tasks/{task_id}")
    assert status == 200
    assert deleted["deleted"]["id"] == task_id

    status, missing = request(base_url, "GET", f"/tasks/{task_id}")
    assert status == 404
    assert "error" in missing


def test_http_errors_are_json_and_status_specific(base_url: str) -> None:
    status, payload = request(base_url, "POST", "/tasks", {"title": " "})
    assert status == 400
    assert "title" in payload["error"]

    status, payload = request(base_url, "POST", "/tasks", raw_body=b"not-json")
    assert status == 400
    assert "valid JSON" in payload["error"]

    status, payload = request(base_url, "POST", "/tasks", {"title": "x", "state": "done"})
    assert status == 400
    assert "open state" in payload["error"]

    status, payload = request(base_url, "GET", "/unknown")
    assert status == 404
    assert payload == {"error": "route not found"}

    status, payload = request(base_url, "DELETE", "/tasks")
    assert status == 404

    status, payload = request(base_url, "GET", "/tasks?state=paused")
    assert status == 400


def test_invalid_transition_over_http(base_url: str) -> None:
    _status, created = request(base_url, "POST", "/tasks", {"title": "Skip state"})
    status, payload = request(
        base_url,
        "PATCH",
        f"/tasks/{created['id']}",
        {"state": "done"},
    )

    assert status == 400
    assert "cannot move" in payload["error"]


def test_parse_args_uses_environment_default(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "env.db"
    monkeypatch.setenv("DEMO_DB_PATH", str(db_path))
    args = parse_args([])

    assert args.host == "127.0.0.1"
    assert args.port == 8080
    assert args.db_path == str(db_path)


def test_run_server_reports_address_and_closes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed = False

    class FakeServer:
        server_address = ("127.0.0.1", 54321)

        def serve_forever(self) -> None:
            raise KeyboardInterrupt

        def server_close(self) -> None:
            nonlocal closed
            closed = True

    monkeypatch.setattr(service, "create_server", lambda *args: FakeServer())
    run_server(
        SimpleNamespace(host="127.0.0.1", port=0, db_path="unused.db")
    )

    assert closed is True


def raw_request(
    base_url: str,
    method: str,
    path: str,
    body: bytes,
    headers: dict[str, str],
) -> tuple[int, dict[str, Any]]:
    parsed = base_url.split("://", 1)[1]
    host, port_text = parsed.rsplit(":", 1)
    connection = http.client.HTTPConnection(host, int(port_text), timeout=5)
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        return response.status, json.loads(response.read().decode("utf-8"))
    finally:
        connection.close()


def test_body_length_validation_over_http(base_url: str) -> None:
    cases = [
        (b"{}", {"Content-Length": "banana"}, "integer"),
        (b"{}", {"Content-Length": "-1"}, "negative"),
        (b"{}", {"Content-Length": "1000001"}, "too large"),
        (b"", {"Content-Length": "0"}, "title"),
    ]
    for body, headers, expected in cases:
        status, payload = raw_request(base_url, "POST", "/tasks", body, headers)
        assert status == 400
        assert expected in payload["error"]


def test_missing_and_non_object_bodies_over_http(base_url: str) -> None:
    parsed = base_url.split("://", 1)[1]
    host, port_text = parsed.rsplit(":", 1)
    connection = http.client.HTTPConnection(host, int(port_text), timeout=5)
    try:
        connection.putrequest("POST", "/tasks")
        connection.endheaders()
        response = connection.getresponse()
        payload = json.loads(response.read().decode("utf-8"))
        assert response.status == 400
        assert "title" in payload["error"]
    finally:
        connection.close()

    status, payload = request(base_url, "POST", "/tasks", raw_body=b"[]")
    assert status == 400
    assert "JSON object" in payload["error"]

    status, payload = request(base_url, "POST", "/tasks", raw_body=b"\xff")
    assert status == 400
    assert "valid JSON" in payload["error"]


def test_wrong_routes_and_open_initial_state(base_url: str) -> None:
    status, payload = request(base_url, "POST", "/unknown", {"title": "x"})
    assert status == 404
    assert payload == {"error": "route not found"}

    status, payload = request(base_url, "PATCH", "/tasks", {"state": "doing"})
    assert status == 404

    status, payload = request(
        base_url,
        "POST",
        "/tasks",
        {"title": "Starts open", "state": "open"},
    )
    assert status == 201
    assert payload["state"] == "open"


def test_service_main_and_module_entrypoint(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}
    monkeypatch.setattr(
        service,
        "run_server",
        lambda args: seen.update(host=args.host, port=args.port),
    )

    assert service.main(["--host", "127.0.0.1", "--port", "0"]) == 0
    assert seen == {"host": "127.0.0.1", "port": 0}

    monkeypatch.setattr(service, "main", lambda: 0)
    with pytest.raises(SystemExit) as exc_info:
        runpy.run_module("examples.demo_app.__main__", run_name="__main__")
    assert exc_info.value.code == 0
