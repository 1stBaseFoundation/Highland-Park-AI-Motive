"""Pure helpers for the factory's BAND handoff protocol.

This module deliberately knows nothing about the BAND SDK transport. The
seat adapters translate room messages into these shapes, and the driver and
tests can exercise the protocol without a network connection.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal

STAGE_MARKER = "FACTORY STAGE"
READY_MARKER = "READY FOR CHECK"
VERDICT_PASS_MARKER = "VERDICT: PASS"
VERDICT_BLOCKED_MARKER = "VERDICT: BLOCKED"
COMPLETE_MARKER = "FACTORY COMPLETE"
BLOCKED_MARKER = "FACTORY BLOCKED"

IncomingKind = Literal[
    "stage",
    "ready",
    "verdict_pass",
    "verdict_blocked",
    "complete",
    "job",
]

CompletionStatus = Literal["passed", "blocked"]


@dataclass(frozen=True)
class Completion:
    """A terminal factory message visible to the driver."""

    status: CompletionStatus
    text: str


def strip_leading_mentions(text: str) -> str:
    """Remove mention tokens at the start of a room message."""

    cleaned = text.lstrip()
    mention = re.compile(r"^@[\w.\-]+(?:/[\w.\-]+)?\s*[:,]?\s*")
    while True:
        updated = mention.sub("", cleaned, count=1)
        if updated == cleaned:
            return cleaned.strip()
        cleaned = updated.lstrip()


def classify_incoming(text: str) -> IncomingKind:
    """Classify a handoff message by its terminal protocol marker."""

    upper = text.upper()
    if VERDICT_BLOCKED_MARKER in upper:
        return "verdict_blocked"
    if COMPLETE_MARKER in upper or BLOCKED_MARKER in upper:
        return "complete"
    if VERDICT_PASS_MARKER in upper:
        return "verdict_pass"
    if READY_MARKER in upper:
        return "ready"
    if STAGE_MARKER in upper:
        return "stage"
    return "job"


def labelled_value(text: str, label: str) -> str:
    """Return the value on a ``Label: value`` line, or an empty string."""

    match = re.search(rf"^{re.escape(label)}:\s*(.*)$", text, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def labelled_block(text: str, label: str) -> str:
    """Return a labelled block and everything following it."""

    match = re.search(rf"^{re.escape(label)}:\s*\n?", text, flags=re.MULTILINE)
    return text[match.end() :].strip() if match else text.strip()


def stage_name(text: str) -> str:
    """Return the stage carried by a handoff, with a stable default."""

    return labelled_value(text, "Stage") or "Stage 1"


def replan_attempt(text: str) -> int:
    """Return the replan attempt recorded in a stage handoff."""

    value = labelled_value(text, "Replan attempt")
    return int(value) if value.isdigit() else 0


def _format_commands(commands: list[tuple[str, int]] | None) -> str:
    if not commands:
        return "none"
    return "\n".join(f"- {command} (exit {exit_code})" for command, exit_code in commands)


def build_stage_message(
    *,
    stage: str,
    expected_result: str,
    check: str,
    scope: str,
    prior_delivery: str,
    job: str,
    replan_attempt_number: int = 0,
) -> str:
    """Build the complete planner-to-builder handoff message."""

    lines = [
        STAGE_MARKER,
        f"Stage: {stage}",
        f"Expected result: {expected_result}",
        f"Check: {check}",
        f"Scope: {scope}",
        f"Prior delivery: {prior_delivery}",
    ]
    if replan_attempt_number:
        lines.append(f"Replan attempt: {replan_attempt_number}")
    lines.extend(["Job:", job.strip()])
    return "\n".join(lines)


def build_ready_message(
    *,
    stage: str,
    files_changed: list[str],
    expected_result: str,
    checks_run: list[tuple[str, int]],
    coverage: str,
    tests_added: list[str],
    exceptions: str,
) -> str:
    """Build the complete builder-to-checker handoff message."""

    return "\n".join(
        [
            READY_MARKER,
            f"Stage: {stage}",
            f"Files changed: {', '.join(files_changed) if files_changed else 'none'}",
            f"Expected result: {expected_result}",
            "Checks run:",
            _format_commands(checks_run),
            f"Coverage: {coverage}",
            f"Tests added: {', '.join(tests_added) if tests_added else 'none'}",
            f"Exceptions: {exceptions}",
        ]
    )


def build_verdict_message(
    *,
    passed: bool,
    stage: str,
    commands_run: list[tuple[str, int]],
    detail: str,
    next_seat: str,
) -> str:
    """Build a checker verdict carrying its evidence to the planner."""

    marker = VERDICT_PASS_MARKER if passed else VERDICT_BLOCKED_MARKER
    return "\n".join(
        [
            marker,
            f"Stage: {stage}",
            "Commands run:",
            _format_commands(commands_run),
            f"Detail: {detail}",
            f"Next seat: {next_seat}",
        ]
    )


def build_completion_message(*, passed: bool, stage: str, detail: str) -> str:
    """Build the planner-to-driver terminal message."""

    marker = COMPLETE_MARKER if passed else BLOCKED_MARKER
    verdict = VERDICT_PASS_MARKER if passed else VERDICT_BLOCKED_MARKER
    return "\n".join(
        [
            marker,
            verdict,
            f"Stage: {stage}",
            f"Detail: {detail}",
        ]
    )


def _participant_value(participant: Any, field: str) -> str:
    value = participant.get(field) if isinstance(participant, dict) else getattr(
        participant, field, None
    )
    return str(value).strip() if value is not None else ""


def _tokens(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", value.lower())


def find_participant(
    participants: Any,
    role: str,
    *,
    exclude_id: str | None = None,
) -> Any | None:
    """Find the room participant whose name or handle identifies a seat."""

    wanted = role.lower()
    best: Any | None = None
    best_score = -1
    for participant in participants or []:
        participant_id = _participant_value(participant, "id")
        if exclude_id and participant_id == exclude_id:
            continue
        name = _participant_value(participant, "name")
        handle = _participant_value(participant, "handle")
        searchable = " ".join([name, handle, participant_id])
        lower_searchable = searchable.lower()
        tokens = _tokens(searchable)
        if wanted not in tokens and wanted not in lower_searchable:
            continue
        score = 1
        if name.lower() == wanted:
            score += 40
        if wanted in _tokens(name):
            score += 20
        if wanted in _tokens(handle):
            score += 15
        if wanted in _tokens(participant_id):
            score += 5
        if wanted in lower_searchable:
            score += 2
        if _participant_value(participant, "type").lower() == "agent":
            score += 1
        if score > best_score:
            best = participant
            best_score = score
    return best


def mention_for_participant(participant: Any) -> str:
    """Return the mention identifier accepted for a participant."""

    handle = _participant_value(participant, "handle")
    if handle:
        return handle if handle.startswith("@") else f"@{handle.lstrip('@')}"
    return _participant_value(participant, "id")


def find_completion(texts: list[str]) -> Completion | None:
    """Return the latest terminal completion message, if one is visible."""

    for text in reversed(texts):
        upper = text.upper()
        if upper.lstrip().startswith("FACTORY JOB"):
            continue
        if COMPLETE_MARKER in upper and VERDICT_PASS_MARKER in upper:
            return Completion(status="passed", text=text)
        if BLOCKED_MARKER in upper:
            return Completion(status="blocked", text=text)
    return None
