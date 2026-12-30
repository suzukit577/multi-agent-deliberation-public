"""Verify DiscussionManager checkpoints and state transitions."""

import time
import unittest
from threading import Event
from typing import Any
from unittest.mock import patch

from httpx2 import Request, Response
from openai import AuthenticationError

from backend.manager import DiscussionManager
from backend.schemas import (
    BriefInterventionCreate,
    BriefSubmission,
    DecisionInterventionCreate,
    DiscussionCreate,
    StopInterventionCreate,
)
from backend.view_models import BriefCheckpointView
from deliberation.state import build_initial_state
from services.discussion_models import (
    DiscussionExecutionError,
    DiscussionSnapshot,
    NodeExecution,
    PreparedNode,
    RunRequest,
)


class _FakeRunner:
    """Simulate brief review and final decisions without a model."""

    def __init__(self) -> None:
        """Initialize the starting phase and minimal state."""
        self.phase = "new"
        self.state = build_initial_state("未設定", model="gpt-test")
        self.closed = False

    @staticmethod
    def new_thread_id() -> str:
        """Return a fixed thread ID accessible to the test."""
        return "discussion-test"

    def prepare_start(self, request: RunRequest, thread_id: str) -> PreparedNode:
        """Return a prepared node before the Facilitator creates the brief."""
        self.state = build_initial_state(
            request.question,
            context=request.context,
            run_profile=request.run_profile,
            model=request.model,
            reasoning_effort=request.reasoning_effort,
            web_search_enabled=request.web_search_enabled,
        )
        return PreparedNode(thread_id, "facilitator_brief", 0, self.state, {"user": request.question}, self.state)

    def prepare_next(self, snapshot: DiscussionSnapshot) -> PreparedNode:
        """Return the Researcher or Decision Editor for the current phase."""
        role = "researcher" if self.phase == "researcher" else "decision_editor"
        return PreparedNode(snapshot.thread_id, role, 1, self.state, {"user": role})

    def execute(self, prepared: PreparedNode, on_delta=None) -> NodeExecution:
        """Complete a regular node and advance to the next checkpoint or completion."""
        if on_delta:
            on_delta("{}")
        content: Any
        if prepared.role == "facilitator_brief":
            content = self._brief()
            self.state["brief"] = content
            self.phase = "waiting_brief"
        elif prepared.role == "researcher":
            content = {"summary": "調査完了", "evidence": [], "warnings": []}
            self.state["research_summary"] = "調査完了"
            self.state["options"] = [{"id": "O1", "name": "限定導入", "evidence_ids": []}]
            self.state["synthesis"] = {"recommendation_id": "O1", "recommendation": "限定導入"}
            self.phase = "waiting_decision"
        else:
            content = {"title": "判断", "recommendation": "限定導入"}
            self.state["final_report"] = content
            self.phase = "complete"
        return NodeExecution(
            prepared.thread_id,
            prepared.role,
            prepared.round_number,
            self.state,
            content,
            prepared.input_prompt,
            0.01,
            {},
            "{}",
        )

    def snapshot(self, thread_id: str) -> DiscussionSnapshot:
        """Map the current phase to the snapshot contract expected by the manager."""
        if self.phase == "waiting_brief":
            return DiscussionSnapshot(
                thread_id, self.state, "brief_review", {"kind": "brief", "brief": self.state["brief"]}
            )
        if self.phase == "researcher":
            return DiscussionSnapshot(thread_id, self.state, "researcher")
        if self.phase == "waiting_decision":
            return DiscussionSnapshot(
                thread_id,
                self.state,
                "decision_review",
                {
                    "kind": "decision",
                    "synthesis": self.state["synthesis"],
                    "options": self.state["options"],
                    "can_continue": True,
                    "remaining_continuations": 2,
                    "issues": [],
                },
            )
        if self.phase == "decision_editor":
            return DiscussionSnapshot(thread_id, self.state, "decision_editor")
        return DiscussionSnapshot(thread_id, self.state, None)

    def resume_brief(self, snapshot: DiscussionSnapshot, brief: dict[str, Any]) -> DiscussionSnapshot:
        """Save the edited brief and pause before the Researcher."""
        self.state["brief"] = brief
        self.phase = "researcher"
        return self.snapshot(snapshot.thread_id)

    def resume_decision(
        self,
        snapshot: DiscussionSnapshot,
        action: str,
        feedback: str,
        target_issue_ids: list[str] | None = None,
    ) -> DiscussionSnapshot:
        """Save approval and pause before the Decision Editor."""
        self.state["decision_action"] = "accept" if action == "accept" else "continue"
        self.state["human_directives"] = [
            {
                "id": "H1",
                "action": action,
                "instruction": feedback,
                "target_issue_ids": target_issue_ids or [],
                "created_cycle": 0,
            }
        ]
        self.phase = "decision_editor"
        return self.snapshot(snapshot.thread_id)

    def delete_thread(self, _: str) -> None:
        """Acknowledge deletion without a real checkpointer."""

    def close(self) -> None:
        """Expose resource cleanup calls to the test."""
        self.closed = True

    @staticmethod
    def _brief() -> dict[str, Any]:
        """Return an editable brief fixture that satisfies the API schema."""
        return {
            "decision_statement": "限定導入を判断する",
            "scope": "対象部門",
            "desired_output": "推奨案",
            "success_state": "次の行動を選べる",
            "decision_criteria": ["効果"],
            "constraints": [],
            "research_questions": ["事例はあるか"],
            "selected_perspectives": ["operations", "risk"],
        }


class _AuthenticationFailureRunner(_FakeRunner):
    """Reproduce provider authentication failure through the DiscussionRunner exception contract."""

    def execute(self, prepared: PreparedNode, on_delta=None) -> NodeExecution:
        """Propagate fatal authentication errors without producing a fallback result."""
        request = Request("POST", "https://api.openai.com/v1/responses")
        response = Response(401, request=request)
        cause = AuthenticationError("unauthorized", response=response, body=None)
        raise DiscussionExecutionError(prepared.role, cause) from cause


class _BlockingRunner(_FakeRunner):
    """Control when a simulated provider call finishes during shutdown."""

    def __init__(self) -> None:
        """Set up events to synchronize execution and release."""
        super().__init__()
        self.started = Event()
        self.release = Event()

    def execute(self, prepared: PreparedNode, on_delta=None) -> NodeExecution:
        """Block the simulated provider call until the test releases it."""
        self.started.set()
        if not self.release.wait(timeout=1):
            raise TimeoutError("test runner was not released")
        return super().execute(prepared, on_delta)


def _wait(manager: DiscussionManager, status: str) -> Any:
    """Wait briefly for a worker to reach the expected state."""
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline:
        view = manager.view("discussion-test")
        if view.status == status:
            return view
        time.sleep(0.01)
    raise AssertionError(f"status did not become {status}")


class DiscussionManagerTest(unittest.TestCase):
    """Check history, events and artifacts across both Human Checkpoints."""

    def setUp(self) -> None:
        """Create a separate fake runner and worker pool for each test."""
        self.manager = DiscussionManager(_FakeRunner(), max_workers=1)  # type: ignore[arg-type]

    def tearDown(self) -> None:
        """Stop accepting worker tasks at teardown."""
        self.manager.shutdown()

    def test_brief_and_final_decision_reach_decision_record(self) -> None:
        """Generate a Decision Record after brief edits and final approval."""
        with patch("backend.manager.setup_error", return_value=""):
            created = self.manager.create(DiscussionCreate(question="導入方法", model="gpt-test"))
        waiting = _wait(self.manager, "waiting_brief")
        self.manager.create_intervention(
            created.id,
            BriefInterventionCreate(
                type="brief_submission",
                brief=BriefSubmission.model_validate(self._brief_from(waiting.interrupt_value)),
            ),
        )
        _wait(self.manager, "waiting_decision")

        self.manager.create_intervention(
            created.id,
            DecisionInterventionCreate(type="decision_submission", action="accept", feedback="段階導入"),
        )
        completed = _wait(self.manager, "complete")

        self.assertIsNotNone(completed.state)
        assert completed.state is not None
        self.assertEqual(completed.state.final_report.recommendation, "限定導入")
        self.assertEqual(completed.interventions[0].type, "brief_submission")
        self.assertEqual(completed.interventions[1].type, "decision_submission")
        self.assertEqual(completed.interventions[1].data["action"], "accept")
        self.assertEqual(
            [item.role for item in completed.messages],
            [
                "facilitator_brief",
                "researcher",
                "decision_editor",
            ],
        )

    @staticmethod
    def _brief_from(value: Any) -> dict[str, Any]:
        """Extract the submission dictionary from the typed brief checkpoint."""
        if not isinstance(value, BriefCheckpointView):
            raise AssertionError("Brief checkpointではありません")
        return value.brief.model_dump()

    def test_stop_while_waiting_is_immediately_terminal(self) -> None:
        """Complete a stop at a Human Checkpoint even when no worker is active."""
        with patch("backend.manager.setup_error", return_value=""):
            created = self.manager.create(DiscussionCreate(question="停止確認", model="gpt-test"))
        _wait(self.manager, "waiting_brief")

        stopped = self.manager.create_intervention(created.id, StopInterventionCreate(type="stop_request"))

        self.assertEqual(stopped.status, "stopped")
        self.assertEqual(stopped.interventions[-1].type, "stop_request")

    def test_provider_authentication_failure_marks_session_failed(self) -> None:
        """Fail the session on authentication errors and never present fallback output as complete."""
        self.manager.shutdown()
        self.manager = DiscussionManager(_AuthenticationFailureRunner(), max_workers=1)  # type: ignore[arg-type]

        with patch("backend.manager.setup_error", return_value=""):
            created = self.manager.create(DiscussionCreate(question="認証失敗", model="gpt-test"))
        failed = _wait(self.manager, "failed")

        self.assertEqual(failed.id, created.id)
        self.assertEqual(failed.messages, [])
        self.assertNotIn("unauthorized", failed.error)

    def test_shutdown_closes_resources_after_active_worker_stops(self) -> None:
        """Release simulated SQLite resources once after the active worker stops."""
        self.manager.shutdown()
        runner = _BlockingRunner()
        self.manager = DiscussionManager(runner, max_workers=1)  # type: ignore[arg-type]

        with patch("backend.manager.setup_error", return_value=""):
            self.manager.create(DiscussionCreate(question="停止中", model="gpt-test"))
        self.assertTrue(runner.started.wait(timeout=1))

        self.manager.shutdown()
        self.assertFalse(runner.closed)
        runner.release.set()
        _wait(self.manager, "stopped")

        deadline = time.monotonic() + 1
        while not runner.closed and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue(runner.closed)


if __name__ == "__main__":
    unittest.main()
