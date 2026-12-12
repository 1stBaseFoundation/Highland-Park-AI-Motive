"""Tests for the scripted room driver and connection checker."""

from __future__ import annotations

import asyncio
import io
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from agents.check_connections import check_seats
from agents.protocol import build_completion_message
from agents.run_room import (
    BandDriverClient,
    execute_run,
    load_room_id,
    main,
    parse_room_id,
    wait_for_completion,
)


class FakeDriverClient:
    """In-memory driver client with canned room visibility."""

    def __init__(self, visible_batches: list[list[str]]) -> None:
        self.participants = [
            SimpleNamespace(
                id="planner-id",
                handle="@me/planner",
                name="Planner",
                type="Agent",
            )
        ]
        self.visible_batches = visible_batches
        self.posts: list[tuple[str, str, Any]] = []

    async def list_participants(self, room_id: str) -> list[Any]:
        assert room_id == "room-1"
        return self.participants

    async def post_message(
        self,
        room_id: str,
        *,
        content: str,
        participant: Any,
    ) -> None:
        self.posts.append((room_id, content, participant))

    async def fetch_visible_messages(self, room_id: str) -> list[str]:
        assert room_id == "room-1"
        if self.visible_batches:
            return self.visible_batches.pop(0)
        return []


def run(coro: Any) -> Any:
    return asyncio.run(coro)


def test_execute_run_returns_zero_only_after_pass() -> None:
    client = FakeDriverClient(
        [
            ["FACTORY JOB\nRehearse"],
            [
                build_completion_message(
                    passed=True,
                    stage="Stage 1",
                    detail="VERDICT: PASS",
                )
            ],
        ]
    )

    result = run(
        execute_run(
            client,
            room_id="room-1",
            job_text="Rehearse",
            timeout_s=1,
            poll_interval_s=0.01,
        )
    )

    assert result == 0
    assert client.posts[0][1].startswith("FACTORY JOB")


def test_execute_run_returns_one_on_blocked_completion() -> None:
    client = FakeDriverClient(
        [
            [
                build_completion_message(
                    passed=False,
                    stage="Stage 1",
                    detail="VERDICT: BLOCKED",
                )
            ]
        ]
    )

    result = run(
        execute_run(
            client,
            room_id="room-1",
            job_text="Rehearse",
            timeout_s=1,
            poll_interval_s=0.01,
        )
    )

    assert result == 1


def test_execute_run_returns_one_without_a_planner() -> None:
    client = FakeDriverClient([])
    client.participants = []

    result = run(
        execute_run(
            client,
            room_id="room-1",
            job_text="Rehearse",
            timeout_s=1,
            poll_interval_s=0.01,
        )
    )

    assert result == 1
    assert client.posts == []


def test_wait_for_completion_times_out() -> None:
    async def fetch() -> list[str]:
        return []

    result = run(
        wait_for_completion(fetch, timeout_s=0.03, poll_interval_s=0.01)
    )

    assert result is None


def test_parse_and_load_room_id() -> None:
    assert parse_room_id('room:\n  room_id: "room-42"\n') == "room-42"
    with pytest.raises(ValueError, match="room.room_id"):
        parse_room_id("room:\n  other: value\n")


def test_load_room_id_prefers_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BAND_ROOM_ID", "room-from-env")
    assert load_room_id(Path("does-not-exist.yaml")) == "room-from-env"


def test_band_driver_client_uses_rest_groups() -> None:
    calls: dict[str, Any] = {}

    class FakeParticipants:
        async def list_agent_chat_participants(self, room_id: str) -> Any:
            calls["participants_room"] = room_id
            return SimpleNamespace(data=[SimpleNamespace(id="planner-id")])

    class FakeMessages:
        async def create_agent_chat_message(
            self,
            room_id: str,
            *,
            message: Any,
        ) -> Any:
            calls["posted_room"] = room_id
            calls["message"] = message
            return SimpleNamespace(ok=True)

    class FakeContext:
        async def get_agent_chat_context(
            self,
            room_id: str,
            *,
            limit: int,
        ) -> Any:
            calls["context_room"] = room_id
            calls["limit"] = limit
            return SimpleNamespace(
                data=[SimpleNamespace(content="FACTORY COMPLETE")]
            )

    client = BandDriverClient("test-key")
    client._client = SimpleNamespace(
        agent_api_participants=FakeParticipants(),
        agent_api_messages=FakeMessages(),
        agent_api_context=FakeContext(),
    )
    planner = SimpleNamespace(
        id="planner-id",
        handle="@me/planner",
        name="Planner",
    )

    async def exercise() -> tuple[list[Any], list[str]]:
        participants = await client.list_participants("room-1")
        await client.post_message(
            "room-1",
            content="FACTORY JOB\nRehearse",
            participant=planner,
        )
        visible = await client.fetch_visible_messages("room-1")
        return participants, visible

    participants, visible = run(exercise())

    assert participants[0].id == "planner-id"
    assert visible == ["FACTORY COMPLETE"]
    assert calls["message"].mentions[0].handle == "@me/planner"


class FakeAgent:
    def __init__(self, *, running: bool, error: Exception | None = None) -> None:
        self.is_running = running
        self._error = error

    async def __aenter__(self) -> "FakeAgent":
        if self._error is not None:
            raise self._error
        return self

    async def __aexit__(self, *args: Any) -> None:
        return None


def test_check_seats_reports_running_and_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import agents.check_connections as connections

    def fake_build_agent(
        name: str,
        *,
        mode: str = "scripted",
        config_path: Any = None,
    ) -> FakeAgent:
        assert mode == "scripted"
        assert config_path is None
        if name == "broken":
            return FakeAgent(running=False, error=RuntimeError("cannot connect"))
        return FakeAgent(running=name == "planner")

    monkeypatch.setattr(connections, "build_agent", fake_build_agent)

    assert run(check_seats(["planner"])) == 0
    assert run(check_seats(["broken"])) == 1
    assert run(check_seats(["builder"])) == 1
    assert run(check_seats(["mystery"])) == 1


def test_run_room_main_reads_job_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import agents.run_room as room

    job_file = tmp_path / "job.txt"
    job_file.write_text("Rehearse from file", encoding="utf-8")
    seen: dict[str, Any] = {}

    async def fake_run_room(
        job_text: str,
        *,
        config_path: Any = None,
        timeout_s: float,
        poll_interval_s: float,
    ) -> int:
        seen["job"] = job_text
        seen["config"] = config_path
        seen["timeout"] = timeout_s
        seen["poll"] = poll_interval_s
        return 0

    monkeypatch.setattr(room, "run_room", fake_run_room)

    assert main(["--job-file", str(job_file), "--timeout", "12"]) == 0
    assert seen["job"] == "Rehearse from file"
    assert seen["timeout"] == 12


def test_room_id_loader_reads_config_and_reports_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("BAND_ROOM_ID", raising=False)
    config = tmp_path / "agent_config.yaml"
    config.write_text(
        'planner:\n  agent_id: planner-id\nroom:\n  room_id: "room-file"\n',
        encoding="utf-8",
    )

    assert load_room_id(config) == "room-file"
    with pytest.raises(FileNotFoundError, match="BAND config not found"):
        load_room_id(tmp_path / "missing.yaml")
    with pytest.raises(ValueError, match="room.room_id"):
        parse_room_id('room:\n  room_id: ""\n')


def test_run_room_core_wires_credentials_room_and_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import agents.run_room as room

    seen: dict[str, Any] = {}

    monkeypatch.setattr(
        room,
        "load_agent_config",
        lambda name, config_path=None: ("driver-id", "driver-key"),
    )
    monkeypatch.setattr(room, "load_room_id", lambda config_path=None: "room-9")

    class FakeBandClient:
        def __init__(self, api_key: str) -> None:
            seen["api_key"] = api_key

    monkeypatch.setattr(room, "BandDriverClient", FakeBandClient)

    async def fake_execute(
        client: Any,
        *,
        room_id: str,
        job_text: str,
        timeout_s: float,
        poll_interval_s: float,
    ) -> int:
        seen["room_id"] = room_id
        seen["job"] = job_text
        return 0

    monkeypatch.setattr(room, "execute_run", fake_execute)

    assert run(room.run_room("Rehearse", timeout_s=3, poll_interval_s=1)) == 0
    assert seen == {
        "api_key": "driver-key",
        "room_id": "room-9",
        "job": "Rehearse",
    }


def test_run_room_main_accepts_positional_and_stdin_jobs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import agents.run_room as room

    seen: list[str] = []

    async def fake_run_room(
        job_text: str,
        *,
        config_path: Any = None,
        timeout_s: float,
        poll_interval_s: float,
    ) -> int:
        seen.append(job_text)
        return 0

    monkeypatch.setattr(room, "run_room", fake_run_room)
    monkeypatch.setattr(sys, "stdin", io.StringIO("Job from stdin"))

    assert main(["positional", "job"]) == 0
    assert main([]) == 0
    assert seen == ["positional job", "Job from stdin"]


def test_run_room_main_rejects_empty_job_and_reports_runtime_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import agents.run_room as room

    class TtyStdin(io.StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.setattr(sys, "stdin", TtyStdin(""))
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 2
    with pytest.raises(SystemExit) as exc_info:
        main([" "])
    assert exc_info.value.code == 2

    async def failing_run_room(
        job_text: str,
        *,
        config_path: Any = None,
        timeout_s: float,
        poll_interval_s: float,
    ) -> int:
        raise RuntimeError("room unavailable")

    monkeypatch.setattr(room, "run_room", failing_run_room)
    assert main(["Rehearse"]) == 1


def test_check_connections_main_delegates_to_check_seats(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import agents.check_connections as connections

    seen: dict[str, Any] = {}

    async def fake_check_seats(
        names: list[str],
        *,
        mode: str,
        config_path: Any,
    ) -> int:
        seen["names"] = names
        seen["mode"] = mode
        seen["config_path"] = config_path
        return 0

    monkeypatch.setattr(connections, "check_seats", fake_check_seats)

    assert connections.main(["planner", "builder"]) == 0
    assert seen["names"] == ["planner", "builder"]
