"""Business logic and SQLite storage for the rehearsal task service."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

VALID_STATES: frozenset[str] = frozenset({"open", "doing", "done", "cancelled"})
_ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "open": frozenset({"open", "doing", "cancelled"}),
    "doing": frozenset({"open", "doing", "done", "cancelled"}),
    "done": frozenset({"done", "open"}),
    "cancelled": frozenset({"cancelled"}),
}
_MAX_TITLE_LENGTH = 200


class ValidationError(ValueError):
    """Raised when caller-supplied task data is invalid."""


class NotFoundError(LookupError):
    """Raised when a task ID does not exist."""


class InvalidTransitionError(ValidationError):
    """Raised when a task state transition is not allowed."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _validate_title(title: object) -> str:
    if not isinstance(title, str):
        raise ValidationError("title must be a string")
    cleaned = title.strip()
    if not cleaned:
        raise ValidationError("title must not be empty")
    if len(cleaned) > _MAX_TITLE_LENGTH:
        raise ValidationError("title must be at most 200 characters")
    return cleaned


def _validate_state(state: object) -> str:
    if not isinstance(state, str) or state not in VALID_STATES:
        allowed = ", ".join(sorted(VALID_STATES))
        raise ValidationError(f"state must be one of: {allowed}")
    return state


def _validate_item_id(item_id: object) -> str:
    if not isinstance(item_id, str) or not item_id.strip():
        raise ValidationError("item id must not be empty")
    return item_id.strip()


@dataclass(frozen=True)
class Item:
    """One task stored by the rehearsal service."""

    id: str
    title: str
    state: str
    created_at: str
    updated_at: str

    def to_dict(self) -> dict[str, str]:
        """Return the JSON-ready representation of this item."""

        return {
            "id": self.id,
            "title": self.title,
            "state": self.state,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class TaskStore:
    """SQLite-backed repository for rehearsal tasks."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialise()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialise(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    state TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _row_to_item(row: sqlite3.Row) -> Item:
        return Item(
            id=row["id"],
            title=row["title"],
            state=row["state"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def create(self, title: object) -> Item:
        """Create a new open task and return it."""

        cleaned_title = _validate_title(title)
        now = _now_iso()
        item = Item(
            id=str(uuid.uuid4()),
            title=cleaned_title,
            state="open",
            created_at=now,
            updated_at=now,
        )
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO tasks (id, title, state, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (item.id, item.title, item.state, item.created_at, item.updated_at),
            )
        return item

    def get(self, item_id: object) -> Item:
        """Return one task by ID, or raise :class:`NotFoundError`."""

        cleaned_id = _validate_item_id(item_id)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, title, state, created_at, updated_at FROM tasks WHERE id = ?",
                (cleaned_id,),
            ).fetchone()
        if row is None:
            raise NotFoundError(f"task not found: {cleaned_id}")
        return self._row_to_item(row)

    def list_items(self, state: object = None) -> list[Item]:
        """List tasks in creation order, optionally filtered by state."""

        with self._connect() as connection:
            if state is None:
                rows = connection.execute(
                    "SELECT id, title, state, created_at, updated_at FROM tasks "
                    "ORDER BY created_at, id"
                ).fetchall()
            else:
                cleaned_state = _validate_state(state)
                rows = connection.execute(
                    "SELECT id, title, state, created_at, updated_at FROM tasks "
                    "WHERE state = ? ORDER BY created_at, id",
                    (cleaned_state,),
                ).fetchall()
        return [self._row_to_item(row) for row in rows]

    def update_state(self, item_id: object, state: object) -> Item:
        """Move a task to a new valid state and return the updated task."""

        item = self.get(item_id)
        cleaned_state = _validate_state(state)
        if cleaned_state not in _ALLOWED_TRANSITIONS[item.state]:
            allowed = ", ".join(sorted(_ALLOWED_TRANSITIONS[item.state]))
            raise InvalidTransitionError(
                f"cannot move a {item.state} task to {cleaned_state}; "
                f"allowed next states: {allowed}"
            )
        updated = Item(
            id=item.id,
            title=item.title,
            state=cleaned_state,
            created_at=item.created_at,
            updated_at=_now_iso(),
        )
        with self._connect() as connection:
            connection.execute(
                "UPDATE tasks SET state = ?, updated_at = ? WHERE id = ?",
                (updated.state, updated.updated_at, updated.id),
            )
        return updated

    def delete(self, item_id: object) -> Item:
        """Delete a task and return the deleted record."""

        item = self.get(item_id)
        with self._connect() as connection:
            connection.execute("DELETE FROM tasks WHERE id = ?", (item.id,))
        return item
