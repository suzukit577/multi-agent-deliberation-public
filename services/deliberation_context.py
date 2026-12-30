"""Build prompts, cycle numbers and display content consistently for agent nodes."""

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
    """Collect prompts for concurrent specialists in one inspectable dictionary."""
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
    """Determine the prompt and deliberation cycle for the role."""
    return PreparedNode(
        thread_id=thread_id,
        role=role,
        # Show automatic revisions as separate cycles so users can trace a change to its challenge.
        round_number=0 if role == "facilitator_brief" else state_before.get("deliberation_cycles", 0) + 1,
        state_before=state_before,
        input_prompt=PROMPT_BUILDERS[role](state_before),
        graph_input=graph_input,
    )


def graph_config(thread_id: str) -> dict[str, Any]:
    """Build the checkpoint identifier shared across graph calls."""
    return {"configurable": {"thread_id": thread_id}}


def latest_metrics(state: Mapping[str, Any], role: AgentRole) -> dict[str, Any]:
    """Return the latest metrics for a role."""
    metrics_role = "facilitator" if role.startswith("facilitator_") else role
    if role == "strategist_response":
        metrics_role = "strategist"
    return ((state.get("agent_metrics") or {}).get(metrics_role) or [{}])[-1]


def content_for(role: AgentRole, state: AgentState) -> Any:
    """Extract the role's UI history content from state."""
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
            # Treat a missing audit field in older snapshots as an empty audit.
            "issue_audit": state.get("issue_audit", {}),
        },
        "decision_editor": state["final_report"],
    }
    try:
        return values[role]
    except KeyError as exc:
        raise ValueError(f"Unknown role: {role}") from exc
