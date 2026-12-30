"""Define shared deliberation state and initialization rules."""

from typing import Literal, TypedDict

from deliberation.config import get_run_profile, normalize_run_profile
from llm.model_config import ReasoningEffort, normalize_reasoning_effort
from settings import settings
from utils.output_guard import clean_items, clean_multiline_text, clean_text


class AgentState(TypedDict):
    """Fields and types shared by LangGraph, the execution service and the UI."""

    question: str
    context: str
    input_constraints: list[str]
    stakeholders: list[str]
    model: str
    reasoning_effort: ReasoningEffort
    run_profile: str
    web_search_enabled: bool
    reviewer_count: int
    min_deliberation_cycles: int
    max_deliberation_cycles: int
    max_research_passes: int
    max_human_continuations: int
    deliberation_cycles: int
    research_passes: int
    human_continuations: int
    brief: dict
    human_directives: list[dict]
    research_backlog: list[dict]
    evidence: list[dict]
    research_summary: str
    research_warnings: list[str]
    options: list[dict]
    strategy: dict
    evaluations: list[dict]
    challenge: dict
    feedback_items: list[dict]
    deliberation_turns: list[dict]
    issue_ledger: list[dict]
    issue_audit: dict
    synthesis: dict
    decision_action: Literal["", "accept", "continue"]
    final_report: dict
    agent_metrics: dict[str, list[dict]]


def snapshot_has_interrupt(snapshot) -> bool:
    """Check whether a LangGraph snapshot has a pending interrupt."""
    return bool(snapshot.tasks and snapshot.tasks[0].interrupts)


def snapshot_interrupt_value(snapshot):
    """Return the first interrupt value in a LangGraph snapshot."""
    return snapshot.tasks[0].interrupts[0].value


def build_initial_state(
    question: str,
    context: str = "",
    constraints: list[str] | None = None,
    stakeholders: list[str] | None = None,
    run_profile: str = settings.default_run_profile,
    model: str | None = None,
    reasoning_effort: str | None = None,
    web_search_enabled: bool = True,
) -> AgentState:
    """Build initial LangGraph state from validated input."""
    profile_name = normalize_run_profile(run_profile)
    profile = get_run_profile(profile_name)
    # Fix the model and budget at startup so UI changes cannot affect a run in progress.
    return {
        "question": clean_text(question, settings.max_question_length),
        # Preserve paragraph breaks that distinguish assumptions, exceptions and quoted material.
        "context": clean_multiline_text(context, settings.max_context_length),
        "input_constraints": clean_items(constraints or [], settings.max_input_items, settings.max_input_item_chars),
        "stakeholders": clean_items(stakeholders or [], settings.max_input_items, settings.max_input_item_chars),
        "model": (model or settings.openai_model).strip(),
        "reasoning_effort": normalize_reasoning_effort(reasoning_effort or settings.openai_reasoning_effort),
        "run_profile": profile_name,
        "web_search_enabled": bool(web_search_enabled),
        "reviewer_count": profile.reviewer_count,
        "min_deliberation_cycles": profile.min_deliberation_cycles,
        "max_deliberation_cycles": profile.max_deliberation_cycles,
        "max_research_passes": profile.max_research_passes,
        "max_human_continuations": profile.max_human_continuations,
        "deliberation_cycles": 0,
        "research_passes": 0,
        "human_continuations": 0,
        "brief": {},
        "human_directives": [],
        "research_backlog": [],
        "evidence": [],
        "research_summary": "",
        "research_warnings": [],
        "options": [],
        "strategy": {},
        "evaluations": [],
        "challenge": {},
        "feedback_items": [],
        "deliberation_turns": [],
        "issue_ledger": [],
        "issue_audit": {},
        "synthesis": {},
        "decision_action": "",
        "final_report": {},
        "agent_metrics": {},
    }
