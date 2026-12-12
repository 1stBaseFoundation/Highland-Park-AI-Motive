"""Behaviour tests for the rehearsal service's business logic."""

from pathlib import Path

import pytest

from examples.demo_app.core import (
    InvalidTransitionError,
    NotFoundError,
    TaskStore,
    ValidationError,
)


@pytest.fixture
def store(tmp_path: Path) -> TaskStore:
    return TaskStore(tmp_path / "tasks.db")


def test_create_get_list_and_delete(store: TaskStore) -> None:
    first = store.create("  Write the rehearsal note  ")
    second = store.create("Run the checks")

    assert first.title == "Write the rehearsal note"
    assert first.state == "open"
    assert store.get(first.id) == first
    assert [item.id for item in store.list_items()] == [first.id, second.id]
    assert [item.id for item in store.list_items("open")] == [first.id, second.id]

    deleted = store.delete(first.id)

    assert deleted == first
    with pytest.raises(NotFoundError):
        store.get(first.id)


@pytest.mark.parametrize("title", ["", "   ", 123, None])
def test_create_rejects_invalid_titles(store: TaskStore, title: object) -> None:
    with pytest.raises(ValidationError):
        store.create(title)


def test_create_rejects_overlong_title(store: TaskStore) -> None:
    with pytest.raises(ValidationError, match="200"):
        store.create("x" * 201)


def test_state_transitions_follow_the_workflow(store: TaskStore) -> None:
    item = store.create("Ship the rehearsal")

    doing = store.update_state(item.id, "doing")
    done = store.update_state(item.id, "done")
    reopened = store.update_state(item.id, "open")

    assert doing.state == "doing"
    assert done.state == "done"
    assert reopened.state == "open"
    assert reopened.created_at == item.created_at
    assert reopened.updated_at >= item.updated_at


def test_invalid_transitions_and_states_are_rejected(store: TaskStore) -> None:
    item = store.create("Cannot skip doing")
    cancelled = store.create("Cancel me")
    store.delete(store.update_state(cancelled.id, "cancelled").id)

    with pytest.raises(InvalidTransitionError):
        store.update_state(item.id, "done")
    with pytest.raises(ValidationError):
        store.update_state(item.id, "paused")
    with pytest.raises(ValidationError):
        store.list_items("paused")
    with pytest.raises(NotFoundError):
        store.update_state("missing", "doing")
    with pytest.raises(ValidationError):
        store.get(" ")


def test_cancelled_tasks_are_terminal(store: TaskStore) -> None:
    item = store.create("Cancel this")
    store.update_state(item.id, "cancelled")

    with pytest.raises(InvalidTransitionError):
        store.update_state(item.id, "open")


def test_data_survives_reopening_the_store(tmp_path: Path) -> None:
    db_path = tmp_path / "nested" / "tasks.db"
    created = TaskStore(db_path).create("Persist me")

    reopened = TaskStore(db_path).get(created.id)

    assert reopened.title == "Persist me"
