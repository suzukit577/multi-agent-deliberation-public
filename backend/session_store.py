"""表示用セッションとLangGraph checkpointのSQLite永続化を提供する"""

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
    """指定fileを使う同期LangGraph checkpointerを作成する。

    戻り値は複数worker threadから利用できる。保存先にはpromptや生成内容が含まれる
    """
    connection = _connect(path)
    # stateは組み込みcontainerだけで構成されるため、任意moduleの復元を許可しない
    serializer = JsonPlusSerializer(allowed_msgpack_modules=None)
    return SqliteSaver(connection, serde=serializer)


class SessionStore:
    """React表示の復元に必要なsession snapshotをSQLiteへ保存する"""

    def __init__(self, path: Path):
        """保存先を作成し、thread間で共有するSQLite connectionを初期化する"""
        self._connection = _connect(path)
        self._lock = RLock()
        with self._lock, self._connection:
            # checkpointと別connectionを使うため、WALで読み書きの待ち合わせを抑える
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
        """可変sessionをlock下でJSON snapshotへ変換し、同じIDを置換保存する"""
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
        """保存済みsnapshotを復元し、実行途中だったsessionは失敗状態へ確定する"""
        with self._lock:
            rows = self._connection.execute(
                "SELECT id, payload FROM discussion_sessions ORDER BY updated_at ASC"
            ).fetchall()
        sessions: list[DiscussionSession] = []
        for session_id, serialized in rows:
            try:
                session, interrupted = _restore_session(str(session_id), json.loads(serialized))
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                # 1件の破損で他の議論まで復元不能にしない。原本は調査できるよう削除しない
                logger.exception("Stored discussion could not be restored: id=%s", session_id)
                continue
            sessions.append(session)
            if interrupted:
                self.save(session)
        return sessions

    def delete(self, session_id: str) -> None:
        """指定session snapshotだけを削除する。checkpoint削除はrunnerが担当する"""
        with self._lock, self._connection:
            self._connection.execute("DELETE FROM discussion_sessions WHERE id = ?", (session_id,))

    def close(self) -> None:
        """新しいI/Oを受け付けない時点でSQLite connectionを閉じる"""
        with self._lock:
            self._connection.close()


def _session_payload(session: DiscussionSession) -> dict[str, Any]:
    """runtime専用lock・event・token差分を除いた永続化payloadを返す"""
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
    """同時書き込み待機とPOSIX file権限を設定したSQLite connectionを返す"""
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "posix" and path.parent.name == ".data":
        # 既定保存directoryにはWALも作られるため、database本体だけでなくdirectoryも所有者限定にする
        path.parent.chmod(0o700)
    connection = sqlite3.connect(path, timeout=30, check_same_thread=False)
    if os.name == "posix":
        try:
            # 入力とpromptを保存するため、umask任せのworld-readableなfileを残さない
            path.chmod(0o600)
        except OSError:
            connection.close()
            raise
    return connection


def _restore_session(session_id: str, payload: dict[str, Any]) -> tuple[DiscussionSession, bool]:
    """保存payloadをruntime sessionへ戻し、実行中断を検出したかも返す"""
    if payload.get("schema_version") != _SCHEMA_VERSION:
        # 未知の形式を推測して誤復元せず、個別rowを保全したままskipする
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
    """ISO 8601文字列をtimezone付きdatetimeへ正規化する"""
    parsed = datetime.fromisoformat(str(value))
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _json_default(value: Any) -> str:
    """session payloadに含まれるdatetimeをISO 8601文字列へ変換する"""
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Cannot convert this type to JSON: {type(value).__name__}")
