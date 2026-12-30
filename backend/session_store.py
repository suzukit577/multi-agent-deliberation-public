"""Persist UI sessions and LangGraph checkpoints in SQLite."""

import json
import logging
import os
import sqlite3
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock
from typing import Any, cast

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver

from backend.session import DiscussionSession, SessionStatus
from deliberation.state import AgentState
from services.discussion_models import RunRequest

logger = logging.getLogger(__name__)

_SCHEMA_VERSION = 1
_ACTIVE_STATUSES = frozenset({"starting", "running", "stopping"})
_KNOWN_STATUSES = _ACTIVE_STATUSES | frozenset({"waiting_brief", "waiting_decision", "stopped", "complete", "failed"})
_RESTART_ERROR = "The server restarted and interrupted this run. Review the saved work and start a new discussion."


def create_sqlite_checkpointer(path: Path) -> SqliteSaver:
    """Create a synchronous LangGraph checkpointer shared by worker threads. The file stores prompts and generated content."""
    connection = _connect(path)
    # State uses only built-in containers, so restoration must never load arbitrary modules.
    serializer = JsonPlusSerializer(allowed_msgpack_modules=None)
    return SqliteSaver(connection, serde=serializer)


class SessionStore:
    """Save the session snapshots needed to restore the React view in SQLite."""

    def __init__(self, path: Path):
        """Create the storage location and initialize a SQLite connection shared by worker threads."""
        self._connection = _connect(path)
        self._lock = RLock()
        with self._lock, self._connection:
            # Session and checkpoint connections are separate. WAL reduces contention between reads and writes.
            self._connection.execute("PRAGMA journal_mode=WAL")
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS discussion_sessions (
                    id TEXT PRIMARY KEY,
                    updated_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )

    def save(self, session: DiscussionSession) -> None:
        """Snapshot a mutable session under lock and replace the JSON record with the same ID."""
        with session.lock:
            payload = _session_payload(session)
        serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=_json_default)
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO discussion_sessions (id, updated_at, payload)
                VALUES (?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    updated_at = excluded.updated_at,
                    payload = excluded.payload
                """,
                (session.id, session.updated_at.isoformat(), serialized),
            )

    def load(self) -> list[DiscussionSession]:
        """Restore saved sessions and mark interrupted runs as failed."""
        with self._lock:
            rows = self._connection.execute(
                "SELECT id, payload FROM discussion_sessions ORDER BY updated_at ASC"
            ).fetchall()
        sessions: list[DiscussionSession] = []
        for session_id, serialized in rows:
            try:
                session, interrupted = _restore_session(str(session_id), json.loads(serialized))
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                # Skip corrupt rows individually and preserve them for investigation.
                logger.exception("Stored discussion could not be restored: id=%s", session_id)
                continue
            sessions.append(session)
            if interrupted:
                self.save(session)
        return sessions

    def delete(self, session_id: str) -> None:
        """Delete only this session's snapshot. The runner owns checkpoint deletion."""
        with self._lock, self._connection:
            self._connection.execute("DELETE FROM discussion_sessions WHERE id = ?", (session_id,))

    def close(self) -> None:
        """Close the SQLite connection once new I/O has stopped."""
        with self._lock:
            self._connection.close()


def _session_payload(session: DiscussionSession) -> dict[str, Any]:
    """Build a storage payload without runtime locks, events or token deltas."""
    return {
        "schema_version": _SCHEMA_VERSION,
        "request": asdict(session.request),
        "status": session.status,
        "state": session.state,
        "messages": session.messages,
        "interventions": session.interventions,
        "next_node": session.next_node,
        "interrupt_value": session.interrupt_value,
        "active_round": session.active_round,
        "error": session.error,
        "sequence": session.sequence,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
    }


def _connect(path: Path) -> sqlite3.Connection:
    """Return a SQLite connection with a busy timeout and POSIX file permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "posix" and path.parent.name == ".data":
        # Limit the default directory to its owner because it also holds WAL files.
        path.parent.chmod(0o700)
    connection = sqlite3.connect(path, timeout=30, check_same_thread=False)
    if os.name == "posix":
        try:
            # Stored inputs and prompts require explicit file permissions regardless of the umask.
            path.chmod(0o600)
        except OSError:
            connection.close()
            raise
    return connection


def _restore_session(session_id: str, payload: dict[str, Any]) -> tuple[DiscussionSession, bool]:
    """Restore a runtime session and indicate whether its previous run was interrupted."""
    if payload.get("schema_version") != _SCHEMA_VERSION:
        # Preserve and skip rows in unknown formats to avoid misinterpreting them.
        raise ValueError("unsupported session schema version")
    raw_status = str(payload["status"])
    if raw_status not in _KNOWN_STATUSES:
        raise ValueError(f"unknown session status: {raw_status}")
    interrupted = raw_status in _ACTIVE_STATUSES
    status = cast(SessionStatus, "failed" if interrupted else raw_status)
    updated_at = datetime.now(UTC) if interrupted else _parse_datetime(payload["updated_at"])
    return (
        DiscussionSession(
            id=session_id,
            request=RunRequest(**payload["request"]),
            status=status,
            state=cast(AgentState | None, payload.get("state")),
            messages=list(payload.get("messages", [])),
            interventions=list(payload.get("interventions", [])),
            next_node=payload.get("next_node"),
            interrupt_value=payload.get("interrupt_value"),
            active_round=int(payload.get("active_round", 0)),
            error=_RESTART_ERROR if interrupted else str(payload.get("error", "")),
            sequence=int(payload.get("sequence", 0)),
            created_at=_parse_datetime(payload["created_at"]),
            updated_at=updated_at,
        ),
        interrupted,
    )


def _parse_datetime(value: Any) -> datetime:
    """Normalize an ISO 8601 string to a time zone-aware datetime."""
    parsed = datetime.fromisoformat(str(value))
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _json_default(value: Any) -> str:
    """Convert session datetimes to ISO 8601 strings."""
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Cannot convert this type to JSON: {type(value).__name__}")
