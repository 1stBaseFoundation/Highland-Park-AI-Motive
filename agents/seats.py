"""BAND seat adapters and process entry point.

Scripted seats prove the mention routing and handoff shapes without a model.
Model mode uses the same mandates and protocol through ``LangGraphAdapter``
with an OpenAI-compatible model selected entirely by environment variables.

The BAND SDK is imported only at this seat boundary. Pure protocol logic lives
in :mod:`agents.protocol` so it remains testable without a room connection.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from band import Agent, Emit
from band.adapters import LangGraphAdapter, LangGraphAdapterConfig
from band.core import SimpleAdapter
from band.core.types import PlatformMessage

from agents.protocol import (
    build_completion_message,
    build_ready_message,
    build_stage_message,
    build_verdict_message,
    classify_incoming,
    find_participant,
    labelled_block,
    mention_for_participant,
    replan_attempt,
    stage_name,
    strip_leading_mentions,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
MANDATE_SECTIONS: tuple[str, ...] = (
    "## Owns",
    "## Picks up work",
    "## Passes work on",
    "## Says no when",
)
SeatMode = Literal["scripted", "model"]


@dataclass(frozen=True)
class SeatSpec:
    """One factory seat and the mandate it must carry."""

    key: str
    role: str
    mandate_file: str | None


# Legacy SDK rehearsal seats. The submitted factory runs as BAND Desktop
# seats (Coordinator, Accountant, DevOps, Coder) whose mandates live in
# mandates/; these scripted adapters only prove mention routing offline.
SEATS: dict[str, SeatSpec] = {
    "planner": SeatSpec("planner", "planner", "coordinator.md"),
    "builder": SeatSpec("builder", "builder", "coder.md"),
    "checker": SeatSpec("checker", "checker", "devops.md"),
    "accountant": SeatSpec("accountant", "accountant", "accountant.md"),
    "driver": SeatSpec("driver", "driver", None),
}


def load_mandate(path: Path) -> str:
    """Load a mandate and verify its four required sections are present."""

    if not path.exists():
        raise FileNotFoundError(f"mandate not found: {path}")
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    for section in MANDATE_SECTIONS:
        count = sum(1 for line in lines if line.strip() == section)
        if count != 1:
            raise ValueError(f"{path} must contain exactly one '{section}' heading")
    return text


class ScriptedSeatAdapter(SimpleAdapter[list[PlatformMessage]]):
    """Deterministic no-model seats for wiring rehearsals.

    These adapters intentionally do not pretend to edit code or run project
    checks. Their messages say so, and their only job is to prove that the
    mention-routed handoff chain reaches the driver.
    """

    SUPPORTED_EMIT = frozenset({Emit.TOOL_CALLS})
    SUPPORTED_CAPABILITIES = frozenset()

    def __init__(self, role: str) -> None:
        super().__init__()
        self.role = role.lower()

    async def _peer_mention(self, tools: Any, role: str) -> str | None:
        participants = await tools.get_participants_snapshot()
        participant = find_participant(
            participants,
            role,
            exclude_id=getattr(tools, "agent_id", None),
        )
        return mention_for_participant(participant) if participant else None

    async def _send_to_role(self, tools: Any, role: str, content: str) -> bool:
        mention = await self._peer_mention(tools, role)
        if not mention:
            await tools.no_reply(f"Cannot hand off: no {role} participant was found.")
            return False
        await tools.send_message(content, mentions=[mention])
        return True

    async def on_message(
        self,
        msg: PlatformMessage,
        tools: Any,
        history: list[PlatformMessage],
        participants_msg: str | None,
        contacts_msg: str | None,
        *,
        is_session_bootstrap: bool,
        room_id: str,
    ) -> None:
        """Handle one room message according to this seat's scripted role."""

        del history, participants_msg, contacts_msg, is_session_bootstrap, room_id
        text = strip_leading_mentions(msg.content or "")
        own_id = getattr(tools, "agent_id", None)
        if msg.sender_id and own_id and msg.sender_id == own_id:
            await tools.no_reply("Ignoring this seat's own message.")
            return
        if not text:
            await tools.no_reply("No actionable message content.")
            return
        if self.role == "driver":
            await tools.no_reply("The driver is operated by agents/run_room.py.")
            return

        kind = classify_incoming(text)
        if self.role == "planner":
            await self._planner_turn(tools, text, kind)
        elif self.role == "builder":
            await self._builder_turn(tools, text, kind)
        elif self.role == "checker":
            await self._checker_turn(tools, text, kind)
        else:
            await tools.no_reply(f"Unknown scripted role: {self.role}")

    async def _planner_turn(self, tools: Any, text: str, kind: str) -> None:
        stage = stage_name(text)
        if kind == "verdict_pass":
            content = build_completion_message(
                passed=True,
                stage=stage,
                detail="Checker PASS received. Scripted wiring rehearsal complete.",
            )
            await self._send_to_role(tools, "driver", content)
            return
        if kind == "verdict_blocked":
            if replan_attempt(text) >= 1:
                content = build_completion_message(
                    passed=False,
                    stage=stage,
                    detail=text,
                )
                await self._send_to_role(tools, "driver", content)
                return
            content = build_stage_message(
                stage=stage,
                expected_result="Resolve the checker block and return for verification.",
                check="The checker must report VERDICT: PASS.",
                scope="The files implicated by the checker verdict.",
                prior_delivery=text,
                job=text,
                replan_attempt_number=1,
            )
            await self._send_to_role(tools, "builder", content)
            return

        job = labelled_block(text, "Job") if "\nJob:" in f"\n{text}" else text
        content = build_stage_message(
            stage="Stage 1: wiring rehearsal",
            expected_result=(
                "A checker PASS reaches the planner and then the driver."
            ),
            check="The scripted checker returns VERDICT: PASS to the planner.",
            scope="BAND mention routing and handoff message shapes only.",
            prior_delivery="none",
            job=job,
        )
        await self._send_to_role(tools, "builder", content)

    async def _builder_turn(self, tools: Any, text: str, kind: str) -> None:
        if kind != "stage":
            await tools.no_reply("Builder scripted seat only accepts FACTORY STAGE.")
            return
        content = build_ready_message(
            stage=stage_name(text),
            files_changed=[],
            expected_result=labelled_block(text, "Expected result").splitlines()[0],
            checks_run=[],
            coverage="not applicable to the scripted wiring rehearsal",
            tests_added=[],
            exceptions=(
                "Scripted rehearsal only: no code was changed and no project "
                "checks were run by this seat."
            ),
        )
        await self._send_to_role(tools, "checker", content)

    async def _checker_turn(self, tools: Any, text: str, kind: str) -> None:
        if kind != "ready":
            await tools.no_reply("Checker scripted seat only accepts READY FOR CHECK.")
            return
        content = build_verdict_message(
            passed=True,
            stage=stage_name(text),
            commands_run=[],
            detail=(
                "Scripted wiring rehearsal only: the handoff shape is valid; "
                "no project code was verified."
            ),
            next_seat="planner",
        )
        await self._send_to_role(tools, "planner", content)


def build_model_adapter(spec: SeatSpec, mandate_text: str) -> LangGraphAdapter:
    """Build the env-switched OpenAI-compatible model adapter for one seat."""

    missing = [
        name
        for name in ("MODEL_BASE_URL", "MODEL_NAME", "MODEL_API_KEY")
        if not os.getenv(name)
    ]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"model mode requires environment variables: {joined}")

    from langchain_openai import ChatOpenAI

    llm = ChatOpenAI(
        model=os.environ["MODEL_NAME"],
        base_url=os.environ["MODEL_BASE_URL"],
        api_key=os.environ["MODEL_API_KEY"],
        temperature=0,
    )
    protocol = (
        "\n\nFactory handoff protocol:\n"
        "- Mention the recipient in every handoff and repeat all context the "
        "recipient needs; the recipient cannot see unmentioned room history.\n"
        "- Planner to builder messages begin with FACTORY STAGE and name the "
        "stage, expected result, check, scope, prior delivery, and full job.\n"
        "- Builder to checker messages begin with READY FOR CHECK and include "
        "files changed, commands with exit codes, coverage, tests, and exceptions.\n"
        "- Checker verdicts begin with VERDICT: PASS or VERDICT: BLOCKED and "
        "include the commands run and their exit codes.\n"
        "- Planner terminal messages to the driver begin with FACTORY COMPLETE "
        "or FACTORY BLOCKED.\n"
        "- This conversational adapter cannot edit files or run commands by "
        "itself. If no execution tool is available, state that plainly and "
        "report blocked instead of claiming a check ran."
    )
    config = LangGraphAdapterConfig(custom_section=mandate_text + protocol)
    return LangGraphAdapter(config=config, llm=llm)


def build_adapter(
    spec: SeatSpec,
    *,
    mode: SeatMode = "scripted",
    mandate_root: Path | None = None,
) -> Any:
    """Build the scripted or model adapter for a seat specification."""

    if spec.mandate_file is None:
        return ScriptedSeatAdapter(spec.role)
    root = mandate_root or (REPO_ROOT / "mandates")
    mandate_text = load_mandate(root / spec.mandate_file)
    if mode == "model":
        return build_model_adapter(spec, mandate_text)
    if mode != "scripted":
        raise ValueError(f"unknown seat mode: {mode}")
    return ScriptedSeatAdapter(spec.role)


def build_agent(
    name: str,
    *,
    mode: SeatMode = "scripted",
    config_path: str | Path | None = None,
    mandate_root: Path | None = None,
) -> Agent:
    """Create a BAND agent for one named seat."""

    spec = SEATS.get(name)
    if spec is None:
        choices = ", ".join(sorted(SEATS))
        raise ValueError(f"unknown seat '{name}'; choices: {choices}")
    if name == "driver" and mode == "model":
        raise ValueError("the driver seat is REST/scripted only; model mode is unavailable")
    adapter = build_adapter(spec, mode=mode, mandate_root=mandate_root)
    return Agent.from_config(spec.key, adapter=adapter, config_path=config_path)


async def run_seat(
    name: str,
    *,
    mode: SeatMode = "scripted",
    config_path: str | Path | None = None,
) -> None:
    """Run one seat process until interrupted."""

    agent = build_agent(name, mode=mode, config_path=config_path)
    async with agent:
        await agent.run_forever()


def main(argv: list[str] | None = None) -> int:
    """Run one seat from the command line."""

    parser = argparse.ArgumentParser(description="Run one BAND factory seat")
    parser.add_argument("seat", choices=sorted(SEATS), help="seat to run")
    parser.add_argument("--mode", choices=("scripted", "model"), default="scripted")
    parser.add_argument("--config", help="path to agent_config.yaml")
    args = parser.parse_args(argv)
    try:
        asyncio.run(run_seat(args.seat, mode=args.mode, config_path=args.config))
    except KeyboardInterrupt:
        return 130
    except Exception as error:
        print(f"seat failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
