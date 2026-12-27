"""単一議論をLangGraph上で進め、実行結果をセッションへ反映する"""

import logging

from backend.session import DiscussionSession, InvalidDiscussionStateError, SessionStatus
from services.discussion_models import (
    STRUCTURED_NODES,
    DiscussionExecutionError,
    DiscussionSnapshot,
    PreparedNode,
)
from services.discussion_runner import DiscussionRunner

logger = logging.getLogger(__name__)


class DiscussionWorker:
    """HTTP管理処理から独立して、agent実行と状態遷移を担当する"""

    def __init__(self, runner: DiscussionRunner):
        """共有するLangGraph runnerを保持する"""
        self._runner = runner

    def start(self, session: DiscussionSession) -> None:
        """Facilitator実行を準備し、通常の自動進行へ接続する"""
        try:
            # promptをSSEで先に公開するため、runnerの一括startではなくprepareとexecuteを分ける
            prepared = self._runner.prepare_start(session.request, session.id)
            with session.lock:
                session.state = prepared.state_before
                session.next_node = prepared.role
                session.status = "running"
            if self.stop_if_requested(session):
                return
            self._execute(session, prepared)
            self.drive(session)
        except Exception as exc:  # HTTP境界へ内部例外を流さないためworker最上位で捕捉する
            self._fail(session, exc)

    def drive(self, session: DiscussionSession) -> None:
        """次のinterruptまたは完了へ到達するまで通常ノードを順番に進める"""
        try:
            while True:
                # 同期LLM呼び出しは途中停止できないため、ノード境界ごとに協調停止を確認する
                if self.stop_if_requested(session):
                    return
                snapshot = self._runner.snapshot(session.id)
                if snapshot is None or snapshot.state is None:
                    raise RuntimeError("Could not retrieve the discussion state.")
                self.store_snapshot(session, snapshot)
                if snapshot.complete:
                    with session.lock:
                        session.status = "complete"
                    # clientはイベント受信後にsnapshotを取得するため、巨大stateをイベント履歴へ複製しない
                    session.publish("discussion.completed")
                    return
                if snapshot.waiting_for_input:
                    # 入力待ちではworkerを占有せず、HTTP経由の再開要求が新しいtaskを投入する
                    self._wait_for_input(session, snapshot)
                    return
                self._execute(session, self._runner.prepare_next(snapshot))
        except Exception as exc:  # background taskの失敗を必ず公開用状態へ変換する
            self._fail(session, exc)

    def require_snapshot(self, session: DiscussionSession, expected_node: str) -> DiscussionSnapshot:
        """現在のLangGraph snapshotが想定interruptであることを検証して返す"""
        snapshot = self._runner.snapshot(session.id)
        if snapshot is None or snapshot.next_node != expected_node or not snapshot.waiting_for_input:
            raise InvalidDiscussionStateError(f"The discussion is not waiting for input at {expected_node}.")
        return snapshot

    @staticmethod
    def store_snapshot(session: DiscussionSession, snapshot: DiscussionSnapshot) -> None:
        """runner snapshotを再接続用のセッション表示状態へ反映する"""
        with session.lock:
            session.state = snapshot.state
            session.next_node = snapshot.next_node
            session.interrupt_value = snapshot.interrupt_value

    @staticmethod
    def stop_if_requested(session: DiscussionSession) -> bool:
        """協調停止要求をterminal状態へ確定し、停止したかを返す"""
        with session.lock:
            if not session.stop_requested:
                return False
            session.status = "stopped"
            session.active_role = None
        session.publish("discussion.stopped")
        return True

    def _execute(self, session: DiscussionSession, prepared: PreparedNode) -> None:
        """単一agentを実行し、token差分と確定メッセージをイベント化する"""
        with session.lock:
            session.status = "running"
            session.active_role = prepared.role
            session.active_round = prepared.round_number
            session.active_prompt = prepared.input_prompt
            session.active_output = ""
        session.publish(
            "agent.started",
            {
                "role": prepared.role,
                "round": prepared.round_number,
                "input_prompt": prepared.input_prompt,
                "structured": prepared.role in STRUCTURED_NODES,
            },
        )

        def on_delta(delta: str) -> None:
            """表示復元用の全文を保持しつつ、通信は差分だけを配信する"""
            with session.lock:
                session.active_output += delta
            # tokenごとのdisk writeは生成速度を落とすため、確定messageだけを永続化する
            session.publish("agent.delta", {"role": prepared.role, "delta": delta}, persist=False)

        execution = self._runner.execute(prepared, on_delta)
        message = execution.to_message()
        with session.lock:
            # 確定履歴へ移した後にactive表示を消し、再接続時の二重表示を避ける
            session.messages.append(message)
            session.state = execution.state
            session.active_role = None
            session.active_prompt = {}
            session.active_output = ""
        # 完了イベントでは役割とラウンドだけを通知し、メッセージと状態は GET で再取得する
        session.publish("agent.completed", {"role": prepared.role, "round": prepared.round_number})

    @staticmethod
    def _wait_for_input(session: DiscussionSession, snapshot: DiscussionSnapshot) -> None:
        """LangGraph interruptをReactが処理できる入力要求へ変換する"""
        if snapshot.next_node == "brief_review":
            status: SessionStatus = "waiting_brief"
            data = snapshot.interrupt_value or {"kind": "brief"}
        elif snapshot.next_node == "decision_review":
            status = "waiting_decision"
            data = snapshot.interrupt_value or {"kind": "decision", "can_continue": False}
        else:
            raise RuntimeError(f"Unsupported interrupt node: {snapshot.next_node}")
        with session.lock:
            session.status = status
        session.publish("input.required", {"kind": data.get("kind", "input")})

    @staticmethod
    def _fail(session: DiscussionSession, exc: Exception) -> None:
        """内部例外をログへ残し、ブラウザーには定型エラーだけを公開する"""
        # provider由来のrequest情報や認証情報がHTTP responseへ混入しない公開文面に限定する
        public_message = (
            exc.public_message
            if isinstance(exc, DiscussionExecutionError)
            else "The discussion failed. Check the server logs for details."
        )
        logger.exception("Discussion worker failed: id=%s", session.id, exc_info=exc)
        with session.lock:
            session.status = "failed"
            session.error = public_message
            session.active_role = None
        session.publish("discussion.failed", {"message": public_message})
