"""議論ランナーがAPI、CLI、UIと共有する実行データ契約を定義する"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from deliberation.state import AgentState
from llm.model_config import ReasoningEffort, normalize_reasoning_effort, reasoning_effort_for_model
from settings import settings

DeltaHandler = Callable[[str], None]
AgentRole = Literal[
    "facilitator_brief",
    "researcher",
    "strategist",
    "strategist_response",
    "review_panel",
    "challenger",
    "facilitator_synthesis",
    "decision_editor",
]
STRUCTURED_NODES: frozenset[AgentRole] = frozenset({
    "facilitator_brief",
    "strategist",
    "strategist_response",
    "review_panel",
    "challenger",
    "facilitator_synthesis",
    "decision_editor",
})


@dataclass(frozen=True, slots=True)
class RunRequest:
    """新規熟議の入力と、その実行中に固定するOpenAI設定"""

    question: str
    context: str
    constraints: list[str]
    stakeholders: list[str]
    run_profile: str
    model: str
    reasoning_effort: ReasoningEffort = field(
        default_factory=lambda: normalize_reasoning_effort(settings.openai_reasoning_effort)
    )
    web_search_enabled: bool = True

    def __post_init__(self) -> None:
        """モデルが受理する推論強度を確定し、全agentへ同じ値を渡す"""
        # ResearcherはSDKを直接使うため、adapterごとの補正に任せるとagent間で設定が分かれる
        resolved = reasoning_effort_for_model(self.model, self.reasoning_effort)
        object.__setattr__(self, "reasoning_effort", resolved)


@dataclass(frozen=True, slots=True)
class DiscussionSnapshot:
    """APIやCLIが参照するLangGraph snapshotの読み取りモデル"""

    thread_id: str
    state: AgentState | None
    next_node: str | None
    interrupt_value: Any = None

    @property
    def waiting_for_input(self) -> bool:
        """ユーザーによるinterruptの再開値を待っているかを返す"""
        return self.interrupt_value is not None

    @property
    def complete(self) -> bool:
        """開始済みグラフに次ノードがなく、実行が完了しているかを返す"""
        return self.state is not None and self.next_node is None


@dataclass(frozen=True, slots=True)
class NodeExecution:
    """1ノードの実行結果をUI、成果物、テストへ渡す"""

    thread_id: str
    role: AgentRole
    round_number: int
    state: AgentState
    content: Any
    input_prompt: dict[str, str]
    elapsed: float
    metrics: dict[str, Any]
    raw_output: str = ""

    def to_message(self) -> dict[str, Any]:
        """UI表示と成果物出力で共有できる履歴辞書へ変換する"""
        message = {
            "role": self.role,
            "round": self.round_number,
            "content": self.content,
            "elapsed": self.elapsed,
            "metrics": self.metrics,
            "input_prompt": self.input_prompt,
        }
        # 自由文agentでは確定本文と同じになるため、検証価値のあるstructured outputだけrawを保持する
        if self.role in STRUCTURED_NODES:
            message["raw_output"] = self.raw_output
        return message


@dataclass(frozen=True, slots=True)
class PreparedNode:
    """LLM呼び出し前にUIへ提示できる、実行予定ノードと入力prompt"""

    thread_id: str
    role: AgentRole
    round_number: int
    state_before: AgentState
    input_prompt: dict[str, str]
    graph_input: AgentState | None = None


class DiscussionExecutionError(RuntimeError):
    """議論ノードの実行失敗をロール名付きで通知する"""

    def __init__(self, role: str, cause: Exception):
        """失敗したロールと元例外を保持する"""
        super().__init__(f"{role} failed: {cause}")
        self.role = role
        self.__cause__ = cause

    @property
    def public_message(self) -> str:
        """内部例外を含まないブラウザー表示用メッセージを返す"""
        return f"The {self.role} step failed. Check the server logs for details."


class DiscussionInputError(ValueError):
    """Human Checkpointでユーザーが修正できる公開可能な入力エラー"""
