"""agentノードのprompt、cycle番号、表示内容を共通規則で組み立てる"""

from collections.abc import Mapping
from typing import Any

from agents.challenger import build_challenger_input_prompt
from agents.decision_editor import build_decision_editor_input_prompt
from agents.facilitator import build_brief_input_prompt, build_synthesis_input_prompt
from agents.researcher import build_researcher_input_prompt
from agents.reviewer import build_reviewer_input_prompt
from agents.strategist import build_strategist_input_prompt, build_strategist_response_input_prompt
from deliberation.roles import PERSPECTIVES
from deliberation.state import AgentState
from services.discussion_models import AgentRole, PreparedNode


def _review_panel_prompt(state: AgentState) -> dict[str, str]:
    """並列実行する各専門ロールのpromptを1つのinspectable dictへまとめる"""
    result: dict[str, str] = {}
    for perspective_id in state["brief"].get("selected_perspectives", [])[: state["reviewer_count"]]:
        if perspective := PERSPECTIVES.get(perspective_id):
            prompt = build_reviewer_input_prompt(state, perspective)
            result[f"{perspective.label} system"] = prompt["system"]
            result[f"{perspective.label} user"] = prompt["user"]
    return result


PROMPT_BUILDERS = {
    "facilitator_brief": build_brief_input_prompt,
    "researcher": build_researcher_input_prompt,
    "strategist": build_strategist_input_prompt,
    "strategist_response": build_strategist_response_input_prompt,
    "review_panel": _review_panel_prompt,
    "challenger": build_challenger_input_prompt,
    "facilitator_synthesis": build_synthesis_input_prompt,
    "decision_editor": build_decision_editor_input_prompt,
}


def prepare_node(
    thread_id: str,
    role: AgentRole,
    state_before: AgentState,
    graph_input: AgentState | None,
) -> PreparedNode:
    """ロールに対応するpromptと熟議cycle番号を確定する"""
    return PreparedNode(
        thread_id=thread_id,
        role=role,
        # 自動再設計も独立cycleとして表示し、どの反証で案が変わったか追えるようにする
        round_number=0 if role == "facilitator_brief" else state_before.get("deliberation_cycles", 0) + 1,
        state_before=state_before,
        input_prompt=PROMPT_BUILDERS[role](state_before),
        graph_input=graph_input,
    )


def graph_config(thread_id: str) -> dict[str, Any]:
    """全グラフ呼び出しで共有するcheckpoint識別子を作る"""
    return {"configurable": {"thread_id": thread_id}}


def latest_metrics(state: Mapping[str, Any], role: AgentRole) -> dict[str, Any]:
    """指定ロールの直近メトリクスを返す"""
    metrics_role = "facilitator" if role.startswith("facilitator_") else role
    if role == "strategist_response":
        metrics_role = "strategist"
    return ((state.get("agent_metrics") or {}).get(metrics_role) or [{}])[-1]


def content_for(role: AgentRole, state: AgentState) -> Any:
    """stateからUI履歴へ保存するロール別コンテンツを取り出す"""
    values = {
        "facilitator_brief": state["brief"],
        "researcher": {
            "summary": state["research_summary"],
            "research_backlog": state.get("research_backlog", []),
            "evidence": state["evidence"],
            "warnings": state["research_warnings"],
        },
        "strategist": {"options": state["options"], **state["strategy"]},
        "strategist_response": {"options": state["options"], **state["strategy"]},
        "review_panel": state["evaluations"],
        "challenger": state["challenge"],
        "facilitator_synthesis": {
            **state["synthesis"],
            "issue_ledger": state["issue_ledger"],
            # 旧snapshotには監査fieldがないため、復元時は空の監査として扱う
            "issue_audit": state.get("issue_audit", {}),
        },
        "decision_editor": state["final_report"],
    }
    try:
        return values[role]
    except KeyError as exc:
        raise ValueError(f"Unknown role: {role}") from exc
