"""Verify that each configured BAND seat can connect.

Run with the venv interpreter from the repository root:

    .venv\\Scripts\\python.exe -m agents.check_connections planner builder checker

Every named seat is started in turn and must report ``is_running=True``
before the process exits. An unknown seat name is a usage error.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from agents.seats import SeatMode, build_agent


async def check_seat(
    name: str,
    *,
    mode: SeatMode = "scripted",
    config_path: str | Path | None = None,
) -> bool:
    """Start one seat briefly and report whether it is running."""

    agent = build_agent(name, mode=mode, config_path=config_path)
    async with agent:
        return bool(agent.is_running)


async def check_seats(
    names: list[str],
    *,
    mode: SeatMode = "scripted",
    config_path: str | Path | None = None,
) -> int:
    """Check seats in order, returning 0 only when every seat connects."""

    failures = 0
    for name in names:
        try:
            running = await check_seat(name, mode=mode, config_path=config_path)
        except Exception as error:
            failures += 1
            print(f"{name}: FAILED ({error})", file=sys.stderr)
            continue
        if running:
            print(f"{name}: running=True")
        else:
            failures += 1
            print(f"{name}: FAILED (is_running is not True)", file=sys.stderr)
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    """Check the requested seats, or all factory seats by default."""

    parser = argparse.ArgumentParser(description="Check BAND seat connections")
    parser.add_argument(
        "seats",
        nargs="*",
        help="seats to check (default: planner builder checker driver)",
    )
    parser.add_argument("--mode", choices=("scripted", "model"), default="scripted")
    parser.add_argument("--config", help="path to agent_config.yaml")
    args = parser.parse_args(argv)
    names = args.seats or ["planner", "builder", "checker", "driver"]
    return asyncio.run(check_seats(names, mode=args.mode, config_path=args.config))


if __name__ == "__main__":
    raise SystemExit(main())
