"""Define LangGraph nodes and their updates to deliberation state."""

from collections.abc import Callable
from functools import cache
from typing import Any, cast

from langgraph.types import interrupt

from agents.challenger import run_challenger
from agents.decision_editor import run_decision_editor
from agents.facilitator import run_brief, run_synthesis
from agents.researcher import run_researcher
from agents.reviewer import run_review_panel
from agents.strategist import run_strategist, run_strategist_response
from deliberation.evidence import merge_evidence, referenced_evidence_ids
from deliberation.feedback import attach_feedback_ids, build_feedback_items
from deliberation.human_directives import append_human_directive
from deliberation.issue_audit import normalize_issue_audit
from deliberation.issues import normalize_issue_ledger
from deliberation.research_backlog import (
    complete_research_requests,
    initialize_research_backlog,
    mark_pending_unresolved,
    merge_research_requests,
    pending_research_requests,
    research_requests_for_human_targets,
)
from deliberation.state import AgentState
from deliberation.turn_updates import (
    turns_after_challenge,
    turns_after_human_directive,
    turns_after_research,
    turns_after_reviews,
    turns_after_strategy,
    turns_after_synthesis,
)
from llm.openai_client import get_chat_model
from settings import settings
from utils.llm_metrics import aggregate_parallel_metrics

ModelFactory = Callable[[str, float, int, str], Any]


@cache
def _llm(model: str, temperature: float, max_output_tokens: int, reasoning_effort: str):
    """Reuse ChatOpenAI instances with matching settings to avoid repeated client and connection setup."""
    return get_chat_model(model, temperature, max_output_tokens, reasoning_effort)


def _append_metrics(state: AgentState, role: str, values: list[dict]) -> dict[str, list[dict]]:
    """Append per-role metrics to a new mapping without mutating existing state."""
    current = {key: list(items) for key, items in state.get("agent_metrics", {}).items()}
    current[role] = current.get(role, []) + values
    return current


def node_facilitator_brief(state: AgentState, *, model_factory: ModelFactory | None = None) -> dict:
    """Have the Facilitator draft a Decision Brief and choose specialist perspectives."""
    brief, metrics = run_brief(
        (model_factory or _llm)(state["model"], 0.2, settings.facilitator_max_output_tokens, state["reasoning_effort"]),
        state,
    )
    return {"brief": brief, "agent_metrics": _append_metrics(state, "facilitator", [metrics])}


def node_brief_review(state: AgentState) -> dict:
    """Pause for human edits and approval of the Decision Brief."""
    brief = interrupt({"kind": "brief", "brief": state["brief"]})
    return {
        "brief": brief,
        "research_backlog": initialize_research_backlog(
            brief,
            search_enabled=state["web_search_enabled"],
        ),
    }


def node_researcher(state: AgentState) -> dict:
    """Run hosted search and add deduplicated evidence to state."""
    active_requests = pending_research_requests(state)
    active_ids = [str(item.get("id", "")) for item in active_requests]
    summary, new_evidence, warnings, metrics = run_researcher(state)
    merge_result = merge_evidence(
        state["evidence"],
        new_evidence,
        protected_ids=referenced_evidence_ids(state),
    )
    evidence = merge_result.items
    new_evidence_ids = {str(item.get("id", "")) for item in new_evidence}
    retained_evidence_ids = [
        str(item.get("id", "")) for item in evidence if str(item.get("id", "")) in new_evidence_ids
    ]
    research_pass = state["research_passes"] + (1 if state["web_search_enabled"] and active_ids else 0)
    backlog = complete_research_requests(state["research_backlog"], active_ids, evidence, research_pass)
    turn_state = cast(
        AgentState,
        {**state, "evidence": evidence, "research_backlog": backlog},
    )
    return {
        "evidence": evidence,
        "research_backlog": backlog,
        "research_summary": summary or state["research_summary"],
        "research_warnings": (
            state["research_warnings"]
            + warnings
            + (
                ["The evidence limit was reached. Some new evidence could not be saved without removing cited sources."]
                if merge_result.discarded_ids
                else []
            )
        )[-4:],
        "research_passes": research_pass,
        "deliberation_turns": turns_after_research(
            turn_state,
            summary,
            active_ids,
            retained_evidence_ids,
        ),
        "agent_metrics": _append_metrics(state, "researcher", [metrics]),
    }


def node_strategist(state: AgentState, *, model_factory: ModelFactory | None = None) -> dict:
    """Have the Strategist develop options and a provisional recommendation from the evidence."""
    options, strategy, metrics = run_strategist(
        (model_factory or _llm)(state["model"], 0.5, settings.strategist_max_output_tokens, state["reasoning_effort"]),
        state,
    )
    return {
        "options": options,
        "strategy": strategy,
        "deliberation_turns": turns_after_strategy(state, options, strategy, response=False),
        "agent_metrics": _append_metrics(state, "strategist", [metrics]),
    }


def node_review_panel(state: AgentState, *, model_factory: ModelFactory | None = None) -> dict:
    """Run the selected specialist roles in parallel and replace their assessments."""
    evaluations, metrics = run_review_panel(
        (model_factory or _llm)(state["model"], 0.3, settings.reviewer_max_output_tokens, state["reasoning_effort"]),
        state,
    )
    return {
        "evaluations": evaluations,
        "deliberation_turns": turns_after_reviews(state, evaluations),
        "agent_metrics": _append_metrics(state, "review_panel", [aggregate_parallel_metrics(metrics)]),
    }


def node_challenger(state: AgentState, *, model_factory: ModelFactory | None = None) -> dict:
    """Have the Challenger test the recommendation's assumptions, evidence and failure conditions."""
    challenge, metrics = run_challenger(
        (model_factory or _llm)(state["model"], 0.2, settings.challenger_max_output_tokens, state["reasoning_effort"]),
        state,
    )
    turns = turns_after_challenge(state, challenge)
    feedback_state = cast(AgentState, {**state, "challenge": challenge, "deliberation_turns": turns})
    feedback_items = build_feedback_items(feedback_state, challenge, turns)
    return {
        "challenge": challenge,
        "feedback_items": feedback_items,
        "deliberation_turns": attach_feedback_ids(turns, feedback_items),
        "agent_metrics": _append_metrics(state, "challenger", [metrics]),
    }


def node_strategist_response(state: AgentState, *, model_factory: ModelFactory | None = None) -> dict:
    """Respond to reviews and challenges in this cycle and revise the options."""
    options, strategy, metrics = run_strategist_response(
        (model_factory or _llm)(state["model"], 0.3, settings.strategist_max_output_tokens, state["reasoning_effort"]),
        state,
    )
    return {
        "options": options,
        "strategy": strategy,
        "deliberation_turns": turns_after_strategy(state, options, strategy, response=True),
        "agent_metrics": _append_metrics(state, "strategist", [metrics]),
    }


def node_facilitator_synthesis(state: AgentState, *, model_factory: ModelFactory | None = None) -> dict:
    """Synthesize the discussion and update the recommendation, research needs and completed cycle count."""
    synthesis, metrics = run_synthesis(
        (model_factory or _llm)(state["model"], 0.1, settings.synthesis_max_output_tokens, state["reasoning_effort"]),
        state,
    )
    issue_updates = synthesis.pop("issue_updates", [])
    issue_audit_input = synthesis.pop("issue_audit", {})
    research_requests = synthesis.pop("research_requests", [])
    issue_ledger = normalize_issue_ledger(issue_updates, state)
    issue_audit = normalize_issue_audit(issue_audit_input, state, issue_ledger)
    research_state = cast(AgentState, {**state, "issue_ledger": issue_ledger})
    research_backlog = merge_research_requests(research_state, research_requests)
    has_pending_research = bool(
        pending_research_requests(cast(AgentState, {**research_state, "research_backlog": research_backlog}))
    )
    can_research = state["web_search_enabled"] and state["research_passes"] < state["max_research_passes"]
    if has_pending_research and not can_research:
        research_backlog = mark_pending_unresolved(research_backlog)
        has_pending_research = False
    # Infer a missing flag from structured requests and proceed to a checkpoint if search is unavailable.
    synthesis["needs_more_research"] = bool(
        (synthesis.get("needs_more_research") or research_requests) and has_pending_research and can_research
    )
    return {
        "synthesis": synthesis,
        "issue_ledger": issue_ledger,
        "issue_audit": issue_audit,
        "research_backlog": research_backlog,
        "deliberation_turns": turns_after_synthesis(state, synthesis, issue_ledger),
        # Count a cycle only after synthesis to exclude partial work before revision.
        "deliberation_cycles": state.get("deliberation_cycles", 0) + 1,
        "agent_metrics": _append_metrics(state, "facilitator", [metrics]),
    }


def node_decision_review(state: AgentState) -> dict:
    """Present the recommendation for approval or a request for further work within budget."""
    can_continue = state["human_continuations"] < state["max_human_continuations"]
    open_issues = [item for item in state["issue_ledger"] if item.get("status") == "open"]
    response = interrupt({
        "kind": "decision",
        "synthesis": state["synthesis"],
        "options": state["options"],
        "can_continue": can_continue,
        "remaining_continuations": max(0, state["max_human_continuations"] - state["human_continuations"]),
        "issues": open_issues,
    })
    payload = response if isinstance(response, dict) else {}
    action = payload.get("action", "accept")
    feedback = str(payload.get("feedback", ""))[: settings.max_feedback_length]
    target_issue_ids = [str(item) for item in payload.get("target_issue_ids", [])][: settings.max_tracked_issues]
    directives = append_human_directive(state, feedback, target_issue_ids, action)
    if action == "continue" and can_continue:
        backlog = merge_research_requests(
            state,
            research_requests_for_human_targets(state, target_issue_ids),
        )
        return {
            "decision_action": "continue",
            "human_directives": directives,
            "research_backlog": backlog,
            "deliberation_turns": turns_after_human_directive(state, feedback, target_issue_ids),
            "human_continuations": state["human_continuations"] + 1,
        }
    return {
        "decision_action": "accept",
        "human_directives": directives,
    }


def node_decision_editor(state: AgentState, *, model_factory: ModelFactory | None = None) -> dict:
    """Have the Decision Editor produce the final Decision Record."""
    report, metrics = run_decision_editor(
        (model_factory or _llm)(
            state["model"], 0.2, settings.decision_editor_max_output_tokens, state["reasoning_effort"]
        ),
        state,
    )
    return {
        "final_report": report,
        "agent_metrics": _append_metrics(state, "decision_editor", [metrics]),
    }
