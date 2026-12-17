"""議論セッションの状態モデルと、管理層で共有する例外を定義する"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import RLock
from typing import Any, Literal

from deliberation.state import AgentState
from services.discussion_models import AgentRole, RunRequest

SessionStatus = Literal[
    "starting",
    "running",
    "waiting_brief",
    "waiting_decision",
    "stopping",
    "stopped",
    "complete",
    "failed",
]
TERMINAL_STATUSES = frozenset({"stopped", "complete", "failed"})
MAX_RETAINED_EVENTS = 5000
MAX_RETAINED_SESSIONS = 50


class DiscussionNotFoundError(KeyError):
    """指定された議論セッションが存在しない場合の例外"""


class InvalidDiscussionStateError(RuntimeError):
    """現在の待機状態では受理できない操作を表す例外"""


class DiscussionConfigurationError(ValueError):
    """LLMプロバイダーまたはモデル設定が実行不能な場合の例外"""


@dataclass(slots=True)
class DiscussionSession:
    """単一議論の表示状態、イベント履歴、排他制御を保持する"""

    id: str
    request: RunRequest
    status: SessionStatus = "starting"
    state: AgentState | None = None
    messages: list[dict[str, Any]] = field(default_factory=list)
    interventions: list[dict[str, Any]] = field(default_factory=list)
    next_node: str | None = None
    interrupt_value: Any = None
    active_role: AgentRole | None = None
    active_round: int = 0
    active_prompt: dict[str, str] = field(default_factory=dict)
    active_output: str = ""
    error: str = ""
    stop_requested: bool = False
    sequence: int = 0
    events: list[dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    lock: RLock = field(default_factory=RLock)
    on_change: Callable[["DiscussionSession"], None] | None = field(default=None, repr=False)

    def publish(self, event_type: str, data: dict[str, Any] | None = None, *, persist: bool = True) -> None:
        """イベントを履歴へ追加し、必要な状態境界では永続化callbackを呼ぶ"""
        with self.lock:
            self.sequence += 1
            self.updated_at = datetime.now(UTC)
            self.events.append({"id": self.sequence, "type": event_type, "data": data or {}})
            # 無制限なtoken差分保持を避けつつ、通常の1議論は最初から再生できる余裕を残す
            if len(self.events) > MAX_RETAINED_EVENTS:
                self.events = self.events[-MAX_RETAINED_EVENTS:]
        # SQLite書き込み中にsession lockを保持せず、snapshot取得やSSE配信を妨げない
        if persist and self.on_change:
            self.on_change(self)
