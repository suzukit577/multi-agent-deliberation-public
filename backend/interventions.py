"""Human Checkpointへの介入を検証し、議論の状態遷移と監査記録へ反映する"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from backend.schemas import (
    BriefInterventionCreate,
    BriefSubmission,
    DecisionInterventionCreate,
    DecisionSubmission,
    InterventionCreate,
    InterventionType,
    StopInterventionCreate,
)
from backend.session import (
    TERMINAL_STATUSES,
    DiscussionSession,
    InvalidDiscussionStateError,
    SessionStatus,
)
from backend.view_models import DiscussionView
from backend.worker import DiscussionWorker
from services.discussion_runner import DiscussionRunner

SessionGetter = Callable[[str], DiscussionSession]
ViewGetter = Callable[[str], DiscussionView]


class InterventionHandler:
    """型付き介入をLangGraph再開または協調停止へ変換する"""

    def __init__(
        self,
        runner: DiscussionRunner,
        worker: DiscussionWorker,
        executor: ThreadPoolExecutor,
        get_session: SessionGetter,
        get_view: ViewGetter,
    ) -> None:
        """状態遷移に必要な共有runner、worker、session参照を保持する"""
        self._runner = runner
        self._worker = worker
        self._executor = executor
        self._get_session = get_session
        self._get_view = get_view

    def create(self, session_id: str, payload: InterventionCreate) -> DiscussionView:
        """介入種別を対応する状態遷移へ振り分け、更新後snapshotを返す"""
        if isinstance(payload, BriefInterventionCreate):
            return self._submit_brief(session_id, payload.brief)
        if isinstance(payload, DecisionInterventionCreate):
            decision = DecisionSubmission(
                action=payload.action,
                feedback=payload.feedback,
                target_issue_ids=payload.target_issue_ids,
            )
            return self._submit_decision(session_id, decision)
        if isinstance(payload, StopInterventionCreate):
            return self._request_stop(session_id)
        raise InvalidDiscussionStateError("Unsupported intervention type.")

    def _submit_brief(self, session_id: str, brief: BriefSubmission) -> DiscussionView:
        """Brief確認待ちを編集済みDecision Briefで再開する"""
        session = self._begin_resume(session_id, "waiting_brief")
        try:
            snapshot = self._worker.require_snapshot(session, "brief_review")
            resumed = self._runner.resume_brief(snapshot, brief.model_dump())
        except Exception:
            self._restore_waiting(session, "waiting_brief")
            raise
        self._worker.store_snapshot(session, resumed)
        intervention = self._record(session, "brief_submission", {"brief": brief.model_dump()})
        self._publish_and_drive(session, intervention)
        return self._get_view(session_id)

    def _submit_decision(self, session_id: str, payload: DecisionSubmission) -> DiscussionView:
        """最終確認の承認または追加検討指示を保存して再開する"""
        session = self._begin_resume(session_id, "waiting_decision")
        try:
            snapshot = self._worker.require_snapshot(session, "decision_review")
            resumed = self._runner.resume_decision(
                snapshot,
                payload.action,
                payload.feedback,
                payload.target_issue_ids,
            )
        except Exception:
            self._restore_waiting(session, "waiting_decision")
            raise
        self._worker.store_snapshot(session, resumed)
        intervention = self._record(
            session,
            "decision_submission",
            {
                "action": payload.action,
                "feedback": payload.feedback.strip(),
                "target_issue_ids": payload.target_issue_ids,
            },
        )
        self._publish_and_drive(session, intervention)
        return self._get_view(session_id)

    def _request_stop(self, session_id: str) -> DiscussionView:
        """実行中ノードの終了後、または入力待ち中に議論を停止する"""
        session = self._get_session(session_id)
        with session.lock:
            if session.status in TERMINAL_STATUSES:
                raise InvalidDiscussionStateError("This discussion has already ended. It can no longer be stopped.")
            session.stop_requested = True
            # 入力待ちではworkerが存在しないため、その場でterminalへ遷移させる
            stopped_immediately = session.status in {"waiting_brief", "waiting_decision"}
            session.status = "stopped" if stopped_immediately else "stopping"
            if stopped_immediately:
                session.active_role = None
            intervention = self._record(session, "stop_request", {})
        # 同期LLM呼び出し自体は中断できないため、実行中は次ノードへ進まない協調停止とする
        session.publish(
            "discussion.stopped" if stopped_immediately else "discussion.stopping",
            {"intervention_id": intervention["id"]},
        )
        return self._get_view(session_id)

    def _begin_resume(self, session_id: str, expected_status: SessionStatus) -> DiscussionSession:
        """待機状態を検証し、二重送信を防ぐため再開中へ先行遷移させる"""
        session = self._get_session(session_id)
        with session.lock:
            if session.status != expected_status:
                raise InvalidDiscussionStateError("This discussion is not waiting for that type of input.")
            session.status = "running"
        # checkpoint再開中のprocess終了を待機状態と誤認しないよう、先行遷移も保存する
        session.publish("discussion.resuming")
        return session

    @staticmethod
    def _restore_waiting(session: DiscussionSession, status: SessionStatus) -> None:
        """再開失敗時に同じ入力を再送できる待機状態へ戻す"""
        with session.lock:
            session.status = status
        session.publish("input.required", {"kind": "brief" if status == "waiting_brief" else "decision"})

    @staticmethod
    def _record(
        session: DiscussionSession,
        kind: InterventionType,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """受理済み介入を一意なIDとUTC時刻付きでsessionへ追記する"""
        record = {
            "id": str(uuid4()),
            "type": kind,
            "created_at": datetime.now(UTC),
            "data": data,
        }
        with session.lock:
            session.interventions.append(record)
        return record

    def _publish_and_drive(self, session: DiscussionSession, intervention: dict[str, Any]) -> None:
        """介入受理を通知し、後続agentを有限worker poolへ投入する"""
        session.publish("intervention.created", {"id": intervention["id"], "type": intervention["type"]})
        self._executor.submit(self._worker.drive, session)
