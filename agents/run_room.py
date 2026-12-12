"""Post one factory job to a BAND room and wait for the terminal verdict.

The driver identity is used only through the BAND REST API. It posts the job
to the planner, then polls the driver-visible room context until the planner
posts ``FACTORY COMPLETE`` with ``VERDICT: PASS`` or a blocked terminal
message. The process exits 0 only on the pass path.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Awaitable, Callable, Protocol

from band.client.rest import AsyncRestClient
from band.config import load_agent_config
from band_rest.types.chat_message_request import ChatMessageRequest
from band_rest.types.chat_message_request_mentions_item import (
    ChatMessageRequestMentionsItem,
)

from agents.protocol import find_completion, find_participant


class DriverClient(Protocol):
    """The subset of BAND REST operations the room driver needs."""

    async def list_participants(self, room_id: str) -> list[Any]:
        """Return participants visible in the room."""

    async def post_message(
        self,
        room_id: str,
        *,
        content: str,
        participant: Any,
    ) -> Any:
        """Post a message mentioning one participant."""

    async def fetch_visible_messages(self, room_id: str) -> list[str]:
        """Return message texts visible to the driver identity."""


class BandDriverClient:
    """BAND REST implementation of the driver client protocol."""

    def __init__(self, api_key: str) -> None:
        self._client = AsyncRestClient(api_key=api_key)

    async def list_participants(self, room_id: str) -> list[Any]:
        response = await self._client.agent_api_participants.list_agent_chat_participants(
            room_id
        )
        return list(response.data)

    async def post_message(
        self,
        room_id: str,
        *,
        content: str,
        participant: Any,
    ) -> Any:
        handle = getattr(participant, "handle", None)
        participant_id = getattr(participant, "id", None)
        name = getattr(participant, "name", None)
        mention = ChatMessageRequestMentionsItem(
            handle=handle,
            id=participant_id,
            name=name,
            kind="mention",
        )
        message = ChatMessageRequest(content=content, mentions=[mention])
        return await self._client.agent_api_messages.create_agent_chat_message(
            room_id,
            message=message,
        )

    async def fetch_visible_messages(self, room_id: str) -> list[str]:
        response = await self._client.agent_api_context.get_agent_chat_context(
            room_id,
            limit=100,
        )
        return [message.content for message in response.data]


def parse_room_id(config_text: str) -> str:
    """Extract ``room.room_id`` from the small known config shape."""

    current_top_level = ""
    for line in config_text.splitlines():
        top_level = re.match(r"^([A-Za-z_][\w-]*):\s*$", line)
        if top_level:
            current_top_level = top_level.group(1)
            continue
        if current_top_level != "room":
            continue
        room_match = re.match(r"^\s+room_id:\s*(.+?)\s*$", line)
        if room_match:
            value = room_match.group(1).strip().strip("\"'")
            if value:
                return value
    raise ValueError("room.room_id was not found in the BAND config")


def load_room_id(config_path: str | Path | None = None) -> str:
    """Load the room ID from the environment or ``agent_config.yaml``."""

    env_room = os.getenv("BAND_ROOM_ID", "").strip()
    if env_room:
        return env_room
    path = Path(config_path or os.getenv("AGENT_CONFIG_PATH", "agent_config.yaml"))
    if not path.exists():
        raise FileNotFoundError(f"BAND config not found: {path}")
    return parse_room_id(path.read_text(encoding="utf-8"))


async def wait_for_completion(
    fetch_messages: Callable[[], Awaitable[list[str]]],
    *,
    timeout_s: float,
    poll_interval_s: float,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    monotonic: Callable[[], float] = time.monotonic,
) -> str | None:
    """Poll driver-visible messages until a terminal factory message appears."""

    deadline = monotonic() + timeout_s
    while True:
        completion = find_completion(await fetch_messages())
        if completion is not None:
            print(completion.text)
            return completion.status
        if monotonic() >= deadline:
            print(
                f"Timed out after {timeout_s:g}s waiting for the factory verdict.",
                file=sys.stderr,
            )
            return None
        await sleep(poll_interval_s)


async def execute_run(
    client: DriverClient,
    *,
    room_id: str,
    job_text: str,
    timeout_s: float = 300,
    poll_interval_s: float = 5,
) -> int:
    """Post the job and return 0 only when the planner reports PASS."""

    participants = await client.list_participants(room_id)
    planner = find_participant(participants, "planner")
    if planner is None:
        print("No planner participant was found in the room.", file=sys.stderr)
        return 1
    await client.post_message(
        room_id,
        content=f"FACTORY JOB\n{job_text.strip()}",
        participant=planner,
    )
    status = await wait_for_completion(
        lambda: client.fetch_visible_messages(room_id),
        timeout_s=timeout_s,
        poll_interval_s=poll_interval_s,
    )
    return 0 if status == "passed" else 1


async def run_room(
    job_text: str,
    *,
    config_path: str | Path | None = None,
    timeout_s: float = 300,
    poll_interval_s: float = 5,
) -> int:
    """Run one job through the configured BAND room."""

    _agent_id, api_key = load_agent_config("driver", config_path=config_path)
    room_id = load_room_id(config_path)
    client = BandDriverClient(api_key)
    return await execute_run(
        client,
        room_id=room_id,
        job_text=job_text,
        timeout_s=timeout_s,
        poll_interval_s=poll_interval_s,
    )


def main(argv: list[str] | None = None) -> int:
    """Run one scripted room job from the command line."""

    parser = argparse.ArgumentParser(description="Run one BAND factory room job")
    parser.add_argument("job", nargs="*", help="job text to post to the planner")
    parser.add_argument("--job-file", help="read the job text from a UTF-8 file")
    parser.add_argument("--config", help="path to agent_config.yaml")
    parser.add_argument("--timeout", type=float, default=300, help="seconds to wait")
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=5,
        help="seconds between room-context polls",
    )
    args = parser.parse_args(argv)
    if args.job_file:
        job_text = Path(args.job_file).read_text(encoding="utf-8").strip()
    elif args.job:
        job_text = " ".join(args.job).strip()
    elif not sys.stdin.isatty():
        job_text = sys.stdin.read().strip()
    else:
        parser.error("provide job text, --job-file, or pipe the job on stdin")
    if not job_text:
        parser.error("job text must not be empty")
    try:
        return asyncio.run(
            run_room(
                job_text,
                config_path=args.config,
                timeout_s=args.timeout,
                poll_interval_s=args.poll_interval,
            )
        )
    except Exception as error:
        print(f"factory run failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
