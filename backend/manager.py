"""議論セッションの生成、入力受付、保持期間を管理する"""

import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import RLock
from typing import Any

import backend.session as session_contracts
from backend.interventions import InterventionHandler
from backend.schemas import DiscussionCreate, InterventionCreate
from backend.session_store import SessionStore, create_sqlite_checkpointer
from backend.state_views import DiscussionStateView
from backend.view_models import AgentMessageView, DiscussionView, InterventionView, MetricsSummaryView
from backend.worker import DiscussionWorker
from deliberation.config import normalize_run_profile
from deliberation.workflow import build_graph
from llm.model_config import normalize_reasoning_effort
from llm.openai_client import setup_error
from services.discussion_models import RunRequest
from services.discussion_runner import DiscussionRunner
from settings import settings
from utils.decision_artifacts import summarize_metrics

logger = logging.getLogger(__name__)


class DiscussionManager:
    """議論セッションを所有し、LLM処理をHTTPリクエストスレッドから分離する"""

    def __init__(
        self,
        runner: DiscussionRunner | None = None,
        max_workers: int = 4,
        session_store: SessionStore | None = None,
    ):
        """runner、有限worker pool、任意のsession永続化を初期化する"""
        if runner is None:
            checkpointer = create_sqlite_checkpointer(settings.database_path)
            runner = DiscussionRunner(build_graph(checkpointer))
            session_store = session_store or SessionStore(settings.database_path)
        self._runner = runner
        self._session_store = session_store
        self._worker = DiscussionWorker(self._runner)
        self._sessions = self._restore_sessions()
        self._sessions_lock = RLock()
        self._shutdown_started = False
        self._resources_closed = False
        # 同時LLM呼び出し数を制限し、OpenAI APIのrate limitと待機queueを無制限に圧迫しない
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="multi-agent-deliberation")
        self._interventions = InterventionHandler(
            self._runner,
            self._worker,
            self._executor,
            self._get,
            self.view,
        )

    def create(self, payload: DiscussionCreate) -> DiscussionView:
        """設定を検証し、Facilitatorから始まるバックグラウンド実行を開始する"""
        if error := setup_error():
            raise session_contracts.DiscussionConfigurationError(error)
        model = payload.model.strip() or settings.openai_model
        if not model or any(character.isspace() for character in model):
            raise session_contracts.DiscussionConfigurationError("Enter a valid model ID.")
        request = RunRequest(
            question=payload.question,
            context=payload.context,
            constraints=payload.constraints,
            stakeholders=payload.stakeholders,
            run_profile=normalize_run_profile(payload.run_profile),
            model=model,
            reasoning_effort=normalize_reasoning_effort(payload.reasoning_effort),
            web_search_enabled=payload.web_search_enabled,
        )
        session_id = self._runner.new_thread_id()
        session = session_contracts.DiscussionSession(
            id=session_id,
            request=request,
            on_change=self._persist_session,
        )
        with self._sessions_lock:
            self._prune_sessions_locked()
            if len(self._sessions) >= session_contracts.MAX_RETAINED_SESSIONS:
                # 全sessionがactiveな場合はmemoryとLLM queueを無制限に増やさず、新規受付を止める
                raise session_contracts.DiscussionConfigurationError(
                    "The limit on active discussions has been reached. Try again after one finishes."
                )
            self._sessions[session_id] = session
        session.publish("discussion.created", {"discussion_id": session_id})
        self._executor.submit(self._worker.start, session)
        return self.view(session_id)

    def view(self, session_id: str) -> DiscussionView:
        """現在のセッションをAPI response用のコピーへ変換する"""
        session = self._get(session_id)
        with session.lock:
            metrics = summarize_metrics((session.state or {}).get("agent_metrics", {}))
            return DiscussionView(
                id=session.id,
                status=session.status,
                # 内部stateを公開read modelへ投影し、OpenAPIとFrontendの契約から偶発的なfieldを除外する
                state=DiscussionStateView.model_validate(session.state) if session.state else None,
                messages=[AgentMessageView.model_validate(item) for item in session.messages],
                # 内部の可変dictを公開schemaで再検証し、監査履歴の破損をAPI境界から漏らさない
                interventions=[InterventionView.model_validate(item) for item in session.interventions],
                next_node=session.next_node,
                interrupt_value=session.interrupt_value,
                active_role=session.active_role,
                active_round=session.active_round,
                active_prompt=dict(session.active_prompt),
                active_output=session.active_output,
                event_cursor=session.sequence,
                error=session.error,
                metrics_summary=MetricsSummaryView.model_validate(metrics),
            )

    def create_intervention(self, session_id: str, payload: InterventionCreate) -> DiscussionView:
        """型付き介入を専用handlerへ渡し、更新後snapshotを返す"""
        return self._interventions.create(session_id, payload)

    def shutdown(self) -> None:
        """workerへ協調停止を要求し、idleな永続resourceを閉じる"""
        if not self._shutdown_started:
            self._shutdown_started = True
            with self._sessions_lock:
                sessions = list(self._sessions.values())
            for session in sessions:
                with session.lock:
                    if session.status in {"starting", "running", "stopping"}:
                        # 同期provider callは中断できないため、完了後に次nodeへ進まない停止flagだけを設定する
                        session.stop_requested = True
                        session.status = "stopping"
            # 待機taskも停止flagを確認してterminal化させ、stoppingのまま永続化される状態を避ける
            self._executor.shutdown(wait=False, cancel_futures=False)
        self._close_idle_resources()

    def delete(self, session_id: str) -> None:
        """終了済みセッションとLangGraph checkpointを削除する"""
        session = self._get(session_id)
        with session.lock:
            if session.status not in session_contracts.TERMINAL_STATUSES:
                raise session_contracts.InvalidDiscussionStateError("Stop the discussion before deleting it.")
        with self._sessions_lock:
            self._sessions.pop(session_id, None)
        if self._session_store:
            self._session_store.delete(session_id)
        self._runner.delete_thread(session_id)

    def events_after(self, session_id: str, cursor: int) -> tuple[list[dict[str, Any]], bool]:
        """指定IDより新しいイベントと、セッション終了可否を返す"""
        session = self._get(session_id)
        with session.lock:
            events = [event for event in session.events if int(event["id"]) > cursor]
            return events, session.status in session_contracts.TERMINAL_STATUSES

    def _get(self, session_id: str) -> session_contracts.DiscussionSession:
        """IDに対応するセッションを返し、不明IDは専用例外へ変換する"""
        with self._sessions_lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise session_contracts.DiscussionNotFoundError(session_id)
        return session

    def _prune_sessions_locked(self) -> None:
        """上限超過時に古いterminalセッションだけを削除する"""
        if len(self._sessions) < session_contracts.MAX_RETAINED_SESSIONS:
            return
        terminal = sorted(
            (session for session in self._sessions.values() if session.status in session_contracts.TERMINAL_STATUSES),
            key=lambda session: session.updated_at,
        )
        for session in terminal[: max(1, len(self._sessions) - session_contracts.MAX_RETAINED_SESSIONS + 1)]:
            self._sessions.pop(session.id, None)
            if self._session_store:
                self._session_store.delete(session.id)
            self._runner.delete_thread(session.id)

    def _restore_sessions(self) -> dict[str, session_contracts.DiscussionSession]:
        """永続storeから最新の保持上限件数を読み、変更callbackを再接続する"""
        if self._session_store is None:
            return {}
        restored = self._session_store.load()
        stale = restored[: -session_contracts.MAX_RETAINED_SESSIONS]
        for session in stale:
            # 手動編集などで上限を超えた場合も、参照不能なcheckpointを残さない
            self._session_store.delete(session.id)
            self._runner.delete_thread(session.id)
        sessions = restored[-session_contracts.MAX_RETAINED_SESSIONS :]
        for session in sessions:
            session.on_change = self._persist_session
        return {session.id: session for session in sessions}

    def _persist_session(self, session: session_contracts.DiscussionSession) -> None:
        """状態境界のsnapshotを保存し、保存障害だけで進行中のLLM処理を失敗させない"""
        try:
            if self._session_store:
                self._session_store.save(session)
        except (OSError, sqlite3.Error, TypeError, ValueError):
            # Provider呼び出し完了後の保存失敗で結果まで破棄せず、server logから調査可能にする
            logger.exception("Discussion session could not be persisted: id=%s", session.id)
        finally:
            # shutdown後の最後のworkerがterminal化した時点で、競合なく永続resourceを解放する
            if self._shutdown_started:
                self._close_idle_resources()

    def _close_idle_resources(self) -> None:
        """background処理がない場合だけSQLite接続を閉じる"""
        with self._sessions_lock:
            if self._resources_closed:
                return
            has_active_session = any(
                session.status in {"starting", "running", "stopping"} for session in self._sessions.values()
            )
            if has_active_session:
                # provider呼び出し中のconnection closeはworkerのcheckpoint保存と競合するため遅延する
                return
            # 複数workerが同時にterminal化してもcloseを一度だけ実行する
            self._resources_closed = True
        if self._session_store:
            self._session_store.close()
        close_runner = getattr(self._runner, "close", None)
        if callable(close_runner):
            close_runner()
