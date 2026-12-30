"""Test restoration of SQLite sessions and LangGraph checkpoints after restart."""

import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict
from unittest.mock import patch

from langchain_core.runnables import RunnableConfig
from langgraph.graph import START, StateGraph

from backend.session import DiscussionSession
from backend.session_store import SessionStore, create_sqlite_checkpointer
from deliberation.state import build_initial_state
from services.discussion_models import RunRequest


class _CounterState(TypedDict):
    """Minimal state for testing checkpoint restoration across processes."""

    value: int


def _increment(state: _CounterState) -> dict[str, int]:
    """Update state to a value distinguishable after persistence."""
    return {"value": state["value"] + 1}


def _request() -> RunRequest:
    """Return fixed settings for session storage tests."""
    return RunRequest(
        question="候補を比較する",
        context="背景",
        constraints=["予算内"],
        stakeholders=["運用担当"],
        run_profile="standard",
        model="gpt-test",
    )


class SessionStoreTest(unittest.TestCase):
    """Check which states can be restored and how interrupted sessions are classified."""

    def setUp(self) -> None:
        """Create a separate database and session store for each test."""
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.path = Path(self._temporary_directory.name) / "sessions.sqlite3"
        self.store = SessionStore(self.path)

    def tearDown(self) -> None:
        """Close SQLite connections and release the temporary directory."""
        self.store.close()
        self._temporary_directory.cleanup()

    def test_waiting_session_round_trips_display_state(self) -> None:
        """Restore pending sessions with the same input, state, history and interrupt."""
        created_at = datetime.now(UTC)
        state = build_initial_state("候補を比較する", model="gpt-test")
        state["feedback_items"] = [
            {
                "id": "F1",
                "cycle": 1,
                "source": "challenger",
                "source_turn_id": "T1",
                "severity": "high",
                "requires_revision": True,
            }
        ]
        state["deliberation_turns"] = [
            {
                "id": "T1",
                "cycle": 1,
                "speaker": "challenger",
                "reply_to_ids": [],
                "feedback_ids": ["F1"],
                "content": "停止条件が必要です。",
            }
        ]
        state["human_directives"] = [
            {
                "id": "H1",
                "action": "continue",
                "instruction": "I1を再検討する",
                "target_issue_ids": ["I1"],
                "created_cycle": 1,
            }
        ]
        state["research_backlog"] = [
            {
                "id": "RQ1",
                "question": "停止条件の事例はあるか",
                "status": "pending",
                "priority": "high",
            }
        ]
        session = DiscussionSession(
            id="waiting-test",
            request=_request(),
            status="waiting_brief",
            state=state,
            messages=[{"role": "facilitator_brief", "content": {"scope": "対象"}}],
            interventions=[
                {
                    "id": "intervention-1",
                    "type": "brief_submission",
                    "created_at": created_at,
                    "data": {"brief": {}},
                }
            ],
            next_node="brief_review",
            interrupt_value={"kind": "brief", "brief": {"scope": "対象"}},
            sequence=7,
            created_at=created_at,
            updated_at=created_at,
        )

        self.store.save(session)
        restored = self.store.load()[0]
        self.assertIsNotNone(restored.state)
        assert restored.state is not None

        self.assertEqual(restored.status, "waiting_brief")
        self.assertEqual(restored.request.constraints, ["予算内"])
        self.assertEqual(restored.state, state)
        self.assertEqual(restored.state["feedback_items"][0]["id"], "F1")
        self.assertEqual(restored.state["deliberation_turns"][0]["feedback_ids"], ["F1"])
        self.assertEqual(restored.state["human_directives"][0]["target_issue_ids"], ["I1"])
        self.assertEqual(restored.state["research_backlog"][0]["id"], "RQ1")
        self.assertEqual(restored.messages, session.messages)
        self.assertEqual(restored.interrupt_value["kind"], "brief")
        self.assertEqual(restored.sequence, 7)

    def test_running_session_becomes_failed_without_active_output(self) -> None:
        """Mark interrupted runs as failed to avoid duplicate execution."""
        session = DiscussionSession(
            id="running-test",
            request=_request(),
            status="running",
            state=build_initial_state("候補を比較する", model="gpt-test"),
            active_role="strategist",
            active_prompt={"user": "比較する"},
            active_output="生成途中",
        )

        self.store.save(session)
        restored = self.store.load()[0]

        self.assertEqual(restored.status, "failed")
        self.assertIn("The server restarted", restored.error)
        self.assertIsNone(restored.active_role)
        self.assertEqual(restored.active_prompt, {})
        self.assertEqual(restored.active_output, "")

    def test_repeated_save_updates_one_snapshot(self) -> None:
        """Read the latest version only after repeated saves under the same ID."""
        session = DiscussionSession(id="repeat-test", request=_request(), status="complete")
        self.store.save(session)
        self.store.save(session)
        session.sequence = 9
        self.store.save(session)

        restored = self.store.load()
        self.assertEqual(len(restored), 1)
        self.assertEqual(restored[0].id, session.id)
        self.assertEqual(restored[0].sequence, 9)

    def test_failed_serialization_preserves_snapshot_and_allows_retry(self) -> None:
        """Keep the prior version on a pre-write failure and allow updates after recovery."""
        session = DiscussionSession(id="retry-test", request=_request(), status="complete")
        self.store.save(session)
        session.sequence = 7
        with patch("backend.session_store.json.dumps", side_effect=TypeError("synthetic failure")):
            with self.assertRaisesRegex(TypeError, "synthetic failure"):
                self.store.save(session)

        self.assertEqual(self.store.load()[0].sequence, 0)
        self.store.save(session)
        self.assertEqual(self.store.load()[0].sequence, 7)

    def test_corrupt_row_does_not_hide_valid_session_or_delete_evidence(self) -> None:
        """Preserve corrupt and unknown-version rows and restore only valid sessions."""
        self.store.save(DiscussionSession(id="valid-test", request=_request(), status="complete"))
        damaged = [("broken-test", "not-json"), ("future-test", '{"schema_version":999}')]
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.executemany(
                "INSERT INTO discussion_sessions (id, updated_at, payload) VALUES (?, ?, ?)",
                [(key, "2026-11-22T00:00:00+00:00", payload) for key, payload in damaged],
            )

        with self.assertLogs("backend.session_store", level="ERROR") as logs:
            restored = self.store.load()
        self.assertEqual([session.id for session in restored], ["valid-test"])
        self.assertEqual(len(logs.records), 2)
        with closing(sqlite3.connect(self.path)) as connection:
            rows = connection.execute(
                "SELECT id, payload FROM discussion_sessions WHERE id != ? ORDER BY id", ("valid-test",)
            ).fetchall()
        self.assertEqual(rows, damaged)

    def test_delete_removes_session_snapshot(self) -> None:
        """Exclude explicitly deleted sessions from the next startup."""
        self.store.save(DiscussionSession(id="delete-test", request=_request(), status="complete"))

        self.store.delete("delete-test")

        self.assertEqual(self.store.load(), [])

    @unittest.skipUnless(os.name == "posix", "POSIX file modeの検証")
    def test_database_file_is_owner_only(self) -> None:
        """Restrict saved files to their owner by default."""
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    @unittest.skipUnless(os.name == "posix", "POSIX directory modeの検証")
    def test_default_data_directory_is_owner_only(self) -> None:
        """Restrict the default .data directory and its WAL files to the owner."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".data" / "sessions.sqlite3"
            store = SessionStore(path)
            store.close()

            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)


class SqliteCheckpointerTest(unittest.TestCase):
    """Check LangGraph state availability after reopening the connection."""

    def test_checkpoint_survives_reopen_and_can_be_deleted(self) -> None:
        """Retrieve a saved thread after reconnection and confirm it disappears after deletion."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoints.sqlite3"
            config: RunnableConfig = {"configurable": {"thread_id": "checkpoint-test"}}
            first_saver = create_sqlite_checkpointer(path)
            first_graph = _counter_graph(first_saver)
            first_graph.invoke({"value": 1}, config)
            first_saver.conn.close()

            second_saver = create_sqlite_checkpointer(path)
            second_graph = _counter_graph(second_saver)
            self.assertEqual(second_graph.get_state(config).values["value"], 2)

            second_saver.delete_thread("checkpoint-test")
            self.assertFalse(second_graph.get_state(config).values)
            second_saver.conn.close()


def _counter_graph(checkpointer):
    """Build a minimal graph with the specified checkpointer."""
    builder = StateGraph(_CounterState)
    builder.add_node("increment", _increment)
    builder.add_edge(START, "increment")
    builder.set_finish_point("increment")
    return builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    unittest.main()
