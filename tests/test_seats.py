"""Offline scripted-seat tests using BAND's FakeAgentTools."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path

import pytest
from band.testing import FakeAgentTools

from agents.seats import (
    ScriptedSeatAdapter,
    build_adapter,
    build_agent,
    build_model_adapter,
    load_mandate,
    main,
    run_seat,
)
from agents.seats import SEATS
from band.core.types import PlatformMessage


def participant(seat: str) -> dict[str, str]:
    return {
        "id": f"{seat}-id",
        "handle": f"@me/{seat}",
        "name": seat.title(),
        "type": "Agent",
        "role": "member",
        "status": "active",
    }


def fake_tools(agent_id: str = "planner-id") -> FakeAgentTools:
    return FakeAgentTools(
        participants=[
            participant("planner"),
            participant("builder"),
            participant("checker"),
            participant("driver"),
        ],
        agent_id=agent_id,
    )


def platform_message(content: str, sender_id: str = "driver-id") -> PlatformMessage:
    return PlatformMessage(
        id="message-1",
        room_id="room-1",
        content=content,
        sender_id=sender_id,
        sender_type="Agent",
        sender_name="Driver",
        message_type="text",
        metadata={},
        created_at=datetime.now(timezone.utc),
    )


def deliver(
    adapter: ScriptedSeatAdapter,
    tools: FakeAgentTools,
    content: str,
    sender_id: str = "driver-id",
) -> None:
    asyncio.run(
        adapter.on_message(
            platform_message(content, sender_id=sender_id),
            tools,
            [],
            None,
            None,
            is_session_bootstrap=False,
            room_id="room-1",
        )
    )


def test_planner_hands_job_to_builder_with_full_context() -> None:
    tools = fake_tools()
    deliver(
        ScriptedSeatAdapter("planner"),
        tools,
        "@me/planner Rehearse the wiring.",
    )

    assert len(tools.messages_sent) == 1
    sent = tools.messages_sent[0]
    assert sent["mentions"] == ["@me/builder"]
    assert "FACTORY STAGE" in sent["content"]
    assert "Rehearse the wiring." in sent["content"]


def test_builder_hands_stage_to_checker() -> None:
    tools = fake_tools("builder-id")
    deliver(
        ScriptedSeatAdapter("builder"),
        tools,
        "FACTORY STAGE\nStage: Stage 1\nExpected result: Wiring works",
    )

    assert len(tools.messages_sent) == 1
    sent = tools.messages_sent[0]
    assert sent["mentions"] == ["@me/checker"]
    assert "READY FOR CHECK" in sent["content"]
    assert "no code was changed" in sent["content"]


def test_checker_passes_verdict_to_planner() -> None:
    tools = fake_tools("checker-id")
    deliver(
        ScriptedSeatAdapter("checker"),
        tools,
        "READY FOR CHECK\nStage: Stage 1",
    )

    assert len(tools.messages_sent) == 1
    sent = tools.messages_sent[0]
    assert sent["mentions"] == ["@me/planner"]
    assert "VERDICT: PASS" in sent["content"]


def test_planner_completes_run_to_driver_after_pass() -> None:
    tools = fake_tools()
    deliver(
        ScriptedSeatAdapter("planner"),
        tools,
        "VERDICT: PASS\nStage: Stage 1",
    )

    assert len(tools.messages_sent) == 1
    sent = tools.messages_sent[0]
    assert sent["mentions"] == ["@me/driver"]
    assert "FACTORY COMPLETE" in sent["content"]


def test_planner_replans_blocked_stage_once_then_reports_block() -> None:
    tools = fake_tools()
    adapter = ScriptedSeatAdapter("planner")

    deliver(adapter, tools, "VERDICT: BLOCKED\nStage: Stage 1\nDetail: failing test")
    assert "Replan attempt: 1" in tools.messages_sent[-1]["content"]
    assert tools.messages_sent[-1]["mentions"] == ["@me/builder"]

    deliver(
        adapter,
        tools,
        "VERDICT: BLOCKED\nStage: Stage 1\nReplan attempt: 1\nDetail: still failing",
    )
    assert "FACTORY BLOCKED" in tools.messages_sent[-1]["content"]
    assert tools.messages_sent[-1]["mentions"] == ["@me/driver"]


def test_scripted_seats_ignore_irrelevant_and_own_messages() -> None:
    tools = fake_tools("builder-id")

    deliver(ScriptedSeatAdapter("builder"), tools, "VERDICT: PASS\nStage: Stage 1")
    deliver(ScriptedSeatAdapter("driver"), tools, "FACTORY STAGE\nStage: Stage 1")
    deliver(ScriptedSeatAdapter("planner"), tools, "")
    deliver(
        ScriptedSeatAdapter("planner"),
        tools,
        "Rehearse",
        sender_id="builder-id",
    )
    deliver(ScriptedSeatAdapter("checker"), tools, "FACTORY STAGE\nStage: Stage 1")
    assert tools.messages_sent == []


def test_missing_peer_settles_turn_without_a_message() -> None:
    tools = FakeAgentTools(
        participants=[participant("planner")],
        agent_id="planner-id",
    )

    deliver(ScriptedSeatAdapter("planner"), tools, "Rehearse the wiring.")

    assert tools.messages_sent == []


def test_unknown_scripted_role_settles_turn_without_a_message() -> None:
    tools = fake_tools("mystery-id")

    deliver(ScriptedSeatAdapter("mystery"), tools, "FACTORY STAGE\nStage: Stage 1")

    assert tools.messages_sent == []


def test_load_mandate_rejects_missing_and_malformed_files(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_mandate(tmp_path / "missing.md")

    malformed = tmp_path / "bad.md"
    malformed.write_text("# Seat\n\n## Owns\nWork\n", encoding="utf-8")
    with pytest.raises(ValueError, match="exactly one"):
        load_mandate(malformed)


def test_build_adapter_returns_scripted_seat() -> None:
    adapter = build_adapter(SEATS["planner"], mode="scripted")
    assert isinstance(adapter, ScriptedSeatAdapter)
    assert adapter.role == "planner"


def test_model_adapter_requires_environment_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in ("MODEL_BASE_URL", "MODEL_NAME", "MODEL_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValueError, match="MODEL_BASE_URL"):
        build_adapter(SEATS["builder"], mode="model")


def test_model_adapter_uses_env_switched_openai_compatible_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MODEL_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("MODEL_NAME", "rehearsal-model")
    monkeypatch.setenv("MODEL_API_KEY", "test-only-key")

    adapter = build_model_adapter(SEATS["checker"], "checker mandate")

    assert "checker mandate" in adapter.config.custom_section
    assert "FACTORY STAGE" in adapter.config.custom_section


def test_build_agent_rejects_unknown_seat_and_model_driver() -> None:
    with pytest.raises(ValueError, match="unknown seat"):
        build_agent("mystery")
    with pytest.raises(ValueError, match="REST/scripted only"):
        build_agent("driver", mode="model")


def test_build_adapter_handles_driver_and_invalid_mode() -> None:
    assert isinstance(build_adapter(SEATS["driver"]), ScriptedSeatAdapter)
    with pytest.raises(ValueError, match="unknown seat mode"):
        build_adapter(SEATS["planner"], mode="other")  # type: ignore[arg-type]


def test_build_agent_loads_named_seat_from_config(tmp_path: Path) -> None:
    config = tmp_path / "agent_config.yaml"
    config.write_text(
        "planner:\n"
        "  agent_id: planner-id\n"
        "  api_key: test-only-key\n",
        encoding="utf-8",
    )

    agent = build_agent("planner", config_path=config)

    assert agent is not None
    assert agent.is_running is False


class FakeSeatAgent:
    """Minimal async-context agent used to exercise run_seat."""

    def __init__(self) -> None:
        self.entered = False
        self.ran = False

    async def __aenter__(self) -> "FakeSeatAgent":
        self.entered = True
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def run_forever(self) -> None:
        self.ran = True


def test_run_seat_enters_agent_context(monkeypatch: pytest.MonkeyPatch) -> None:
    import agents.seats as seats

    fake = FakeSeatAgent()
    monkeypatch.setattr(seats, "build_agent", lambda *args, **kwargs: fake)

    asyncio.run(run_seat("planner"))

    assert fake.entered is True
    assert fake.ran is True


def test_seat_main_success_interrupt_and_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import agents.seats as seats

    async def run_ok(name: str, *, mode: str, config_path: object) -> None:
        assert name == "planner"
        assert mode == "scripted"
        assert config_path is None

    monkeypatch.setattr(seats, "run_seat", run_ok)
    assert main(["planner"]) == 0

    async def run_interrupted(name: str, *, mode: str, config_path: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(seats, "run_seat", run_interrupted)
    assert main(["planner"]) == 130

    async def run_failed(name: str, *, mode: str, config_path: object) -> None:
        raise RuntimeError("connection refused")

    monkeypatch.setattr(seats, "run_seat", run_failed)
    assert main(["planner"]) == 1

