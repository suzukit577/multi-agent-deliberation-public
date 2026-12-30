"""Define session state and exceptions shared by the management layer."""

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
    """The requested discussion session does not exist."""


class InvalidDiscussionStateError(RuntimeError):
    """The current waiting state does not allow the operation."""


class DiscussionConfigurationError(ValueError):
    """The provider or model configuration prevents execution."""


@dataclass(slots=True)
class DiscussionSession:
    """Hold the display state, event history and synchronization primitives for one discussion."""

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
        """Append an event and invoke persistence callbacks at the required state boundaries."""
        with self.lock:
            self.sequence += 1
            self.updated_at = datetime.now(UTC)
            self.events.append({"id": self.sequence, "type": event_type, "data": data or {}})
            # Bound token delta history while allowing a typical discussion to replay from the start.
            if len(self.events) > MAX_RETAINED_EVENTS:
                self.events = self.events[-MAX_RETAINED_EVENTS:]
        # Release the session lock before writing to SQLite so snapshots and SSE can continue.
        if persist and self.on_change:
            self.on_change(self)
