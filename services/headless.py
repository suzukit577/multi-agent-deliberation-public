"""DiscussionRunnerをユーザー入力なしで完了まで進めるヘッドレス実行"""

from collections.abc import Callable
from typing import Any

from deliberation.state import AgentState
from services.discussion_models import NodeExecution, RunRequest
from services.discussion_runner import DiscussionRunner

ExecutionHandler = Callable[[NodeExecution], None]


def run_to_completion(
    runner: DiscussionRunner,
    request: RunRequest,
    on_execution: ExecutionHandler | None = None,
) -> tuple[AgentState, list[dict[str, Any]]]:
    """Briefと推奨案を自動承認し、熟議を最後まで実行する"""
    messages: list[dict[str, Any]] = []
    execution = runner.start(request)
    _record(execution, messages, on_execution)

    # 自動追加調査を含めても十分な上限を固定し、routing不具合による無限実行を防ぐ
    max_steps = 32
    for _ in range(max_steps):
        snapshot = runner.snapshot(execution.thread_id)
        if not snapshot or not snapshot.state:
            raise RuntimeError("Could not retrieve the current state.")
        if snapshot.complete:
            return snapshot.state, messages
        if snapshot.waiting_for_input:
            # CLIは無人実行を保証するため、Briefと最終推奨を編集せず承認する
            if snapshot.next_node == "brief_review":
                value = snapshot.interrupt_value if isinstance(snapshot.interrupt_value, dict) else {}
                runner.resume_brief(snapshot, value.get("brief", {}))
            elif snapshot.next_node == "decision_review":
                runner.resume_decision(snapshot, "accept", "", [])
            else:
                raise RuntimeError(f"Unsupported interrupt node: {snapshot.next_node}")
            continue
        execution = runner.execute_next(snapshot)
        _record(execution, messages, on_execution)
    raise RuntimeError("The run stopped because it exceeded the expected number of steps.")


def _record(
    execution: NodeExecution,
    messages: list[dict[str, Any]],
    on_execution: ExecutionHandler | None,
) -> None:
    """ノード結果を履歴へ追加し、任意の進捗コールバックへ通知する"""
    messages.append(execution.to_message())
    if on_execution:
        on_execution(execution)
