"""Offline tests for the pure factory handoff protocol."""

from types import SimpleNamespace

from agents.protocol import (
    build_completion_message,
    build_ready_message,
    build_stage_message,
    build_verdict_message,
    classify_incoming,
    find_completion,
    find_participant,
    labelled_block,
    labelled_value,
    mention_for_participant,
    replan_attempt,
    stage_name,
    strip_leading_mentions,
)


def test_strip_leading_mentions_removes_repeated_mentions() -> None:
    text = "@me/planner @me/builder: Please rehearse."
    assert strip_leading_mentions(text) == "Please rehearse."


def test_classify_incoming_uses_terminal_markers() -> None:
    assert classify_incoming("FACTORY STAGE\nStage: One") == "stage"
    assert classify_incoming("READY FOR CHECK\nStage: One") == "ready"
    assert classify_incoming("VERDICT: PASS\nStage: One") == "verdict_pass"
    assert classify_incoming("VERDICT: BLOCKED\nStage: One") == "verdict_blocked"
    assert classify_incoming("FACTORY COMPLETE\nVERDICT: PASS") == "complete"
    assert classify_incoming("Please build the rehearsal.") == "job"


def test_label_helpers_read_single_and_multiline_values() -> None:
    text = "Stage: Alpha\nExpected result: Works\nJob:\nLine one\nLine two"
    assert labelled_value(text, "Stage") == "Alpha"
    assert stage_name(text) == "Alpha"
    assert labelled_block(text, "Job") == "Line one\nLine two"
    assert replan_attempt("Replan attempt: not-a-number") == 0
    assert replan_attempt("Replan attempt: 2") == 2


def test_stage_name_defaults_when_label_is_absent() -> None:
    assert stage_name("No labels here") == "Stage 1"


def test_builders_include_the_full_handoff_contract() -> None:
    stage = build_stage_message(
        stage="Stage 1",
        expected_result="It works",
        check="pytest passes",
        scope="agents",
        prior_delivery="none",
        job="Rehearse",
        replan_attempt_number=1,
    )
    ready = build_ready_message(
        stage="Stage 1",
        files_changed=["agents/seats.py"],
        expected_result="It works",
        checks_run=[("pytest -q", 0)],
        coverage="core 100%",
        tests_added=["tests/test_seats.py"],
        exceptions="none",
    )
    verdict = build_verdict_message(
        passed=False,
        stage="Stage 1",
        commands_run=[("pytest -q", 1)],
        detail="one failure",
        next_seat="builder",
    )
    complete = build_completion_message(
        passed=True,
        stage="Stage 1",
        detail="all stages verified",
    )

    assert "FACTORY STAGE" in stage
    assert "Replan attempt: 1" in stage
    assert "READY FOR CHECK" in ready
    assert "pytest -q (exit 0)" in ready
    assert "VERDICT: BLOCKED" in verdict
    assert "pytest -q (exit 1)" in verdict
    assert "FACTORY COMPLETE" in complete


def test_find_participant_matches_objects_and_excludes_self() -> None:
    participants = [
        SimpleNamespace(
            id="planner-1",
            name="Planner",
            handle="@me/planner",
            type="Agent",
        ),
        SimpleNamespace(
            id="builder-1",
            name="Builder Assistant",
            handle="@me/builder-helper",
            type="Agent",
        ),
    ]

    planner = find_participant(participants, "planner", exclude_id="planner-1")
    builder = find_participant(participants, "builder")

    assert planner is None
    assert builder is participants[1]
    assert mention_for_participant(builder) == "@me/builder-helper"


def test_mention_fallbacks() -> None:
    assert mention_for_participant({"handle": "me/checker", "id": "x"}) == "@me/checker"
    assert mention_for_participant({"handle": "", "id": "checker-9"}) == "checker-9"


def test_find_completion_ignores_the_drivers_own_job() -> None:
    texts = [
        "FACTORY JOB\nVERDICT: BLOCKED",
        build_completion_message(passed=True, stage="Stage 1", detail="passed"),
    ]

    completion = find_completion(texts)

    assert completion is not None
    assert completion.status == "passed"


def test_find_participant_score_branches() -> None:
    exact = {"id": "one", "name": "Builder", "handle": "@me/other", "type": "User"}
    handle_only = {
        "id": "two",
        "name": "Assistant",
        "handle": "@me/builder",
        "type": "User",
    }
    id_only = {"id": "builder-3", "name": "Assistant", "handle": "@me/other"}
    no_match = {"id": "four", "name": "Observer", "handle": "@me/observer"}

    assert find_participant([exact], "builder") == exact
    assert find_participant([exact, handle_only], "builder") == exact
    assert find_participant([handle_only], "builder") == handle_only
    assert find_participant([id_only], "builder") == id_only
    assert find_participant([no_match], "builder") is None
    assert find_completion([]) is None
    assert find_completion(["ordinary"]) is None
