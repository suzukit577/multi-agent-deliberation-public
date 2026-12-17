"""DiscussionManagerのHuman Checkpointと状態遷移を検証する"""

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
    """LLMを呼ばずBrief確認と最終判断を再現するrunner代替"""

    def __init__(self) -> None:
        """開始前phaseと最小stateを用意する"""
        self.phase = "new"
        self.state = build_initial_state("未設定", model="gpt-test")
        self.closed = False

    @staticmethod
    def new_thread_id() -> str:
        """テストから取得可能な固定thread IDを返す"""
        return "discussion-test"

    def prepare_start(self, request: RunRequest, thread_id: str) -> PreparedNode:
        """Facilitator Brief実行前の準備済みノードを返す"""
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
        """現在phaseに応じたResearcherまたはDecision Editorを返す"""
        role = "researcher" if self.phase == "researcher" else "decision_editor"
        return PreparedNode(snapshot.thread_id, role, 1, self.state, {"user": role})

    def execute(self, prepared: PreparedNode, on_delta=None) -> NodeExecution:
        """通常ノードを完了させ、次のcheckpointまたは完了へ進める"""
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
        """phaseをmanagerが扱うsnapshot契約へ変換する"""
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
        """編集済みBriefを保存し、Researcher直前へ進める"""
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
        """承認入力を保存し、Decision Editor直前へ進める"""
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
        """実checkpointerを持たないため削除要求を受理するだけにする"""

    def close(self) -> None:
        """resource解放が呼ばれたことをテストから確認可能にする"""
        self.closed = True

    @staticmethod
    def _brief() -> dict[str, Any]:
        """API schemaを満たす編集可能なBrief fixtureを返す"""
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
    """provider認証失敗をDiscussionRunnerと同じ例外契約で再現する"""

    def execute(self, prepared: PreparedNode, on_delta=None) -> NodeExecution:
        """回復不能な認証errorをfallbackへ変換せず送出する"""
        request = Request("POST", "https://api.openai.com/v1/responses")
        response = Response(401, request=request)
        cause = AuthenticationError("unauthorized", response=response, body=None)
        raise DiscussionExecutionError(prepared.role, cause) from cause


class _BlockingRunner(_FakeRunner):
    """shutdown中のprovider call完了を明示的に制御するrunner代替"""

    def __init__(self) -> None:
        """実行開始と解放を同期するeventを用意する"""
        super().__init__()
        self.started = Event()
        self.release = Event()

    def execute(self, prepared: PreparedNode, on_delta=None) -> NodeExecution:
        """テストが解放するまでprovider call相当の処理を待機する"""
        self.started.set()
        if not self.release.wait(timeout=1):
            raise TimeoutError("test runner was not released")
        return super().execute(prepared, on_delta)


def _wait(manager: DiscussionManager, status: str) -> Any:
    """background workerが期待状態へ遷移するまで短時間待つ"""
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline:
        view = manager.view("discussion-test")
        if view.status == status:
            return view
        time.sleep(0.01)
    raise AssertionError(f"status did not become {status}")


class DiscussionManagerTest(unittest.TestCase):
    """2つのHuman Checkpointを通した履歴・イベント・成果物を保護する"""

    def setUp(self) -> None:
        """各テスト専用の偽runnerとworker poolを作る"""
        self.manager = DiscussionManager(_FakeRunner(), max_workers=1)  # type: ignore[arg-type]

    def tearDown(self) -> None:
        """テスト終了後にworker受付を閉じる"""
        self.manager.shutdown()

    def test_brief_and_final_decision_reach_decision_record(self) -> None:
        """編集Briefと最終承認を経てDecision Recordを生成する"""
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
        """型付きBrief checkpointから提出用dictを取り出す"""
        if not isinstance(value, BriefCheckpointView):
            raise AssertionError("Brief checkpointではありません")
        return value.brief.model_dump()

    def test_stop_while_waiting_is_immediately_terminal(self) -> None:
        """worker不在のHuman Checkpointで停止要求がstoppingへ残らない"""
        with patch("backend.manager.setup_error", return_value=""):
            created = self.manager.create(DiscussionCreate(question="停止確認", model="gpt-test"))
        _wait(self.manager, "waiting_brief")

        stopped = self.manager.create_intervention(created.id, StopInterventionCreate(type="stop_request"))

        self.assertEqual(stopped.status, "stopped")
        self.assertEqual(stopped.interventions[-1].type, "stop_request")

    def test_provider_authentication_failure_marks_session_failed(self) -> None:
        """認証失敗時にfallback成果物を完成扱いせずsessionをfailedへ遷移する"""
        self.manager.shutdown()
        self.manager = DiscussionManager(_AuthenticationFailureRunner(), max_workers=1)  # type: ignore[arg-type]

        with patch("backend.manager.setup_error", return_value=""):
            created = self.manager.create(DiscussionCreate(question="認証失敗", model="gpt-test"))
        failed = _wait(self.manager, "failed")

        self.assertEqual(failed.id, created.id)
        self.assertEqual(failed.messages, [])
        self.assertNotIn("unauthorized", failed.error)

    def test_shutdown_closes_resources_after_active_worker_stops(self) -> None:
        """実行中workerより先にSQLite相当resourceを閉じず、停止後に一度だけ解放する"""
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
