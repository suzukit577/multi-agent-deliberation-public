"""Serialize structured state as stable JSON for prompts."""

import json
from typing import Any

from deliberation.human_directives import human_directives_context
from deliberation.state import AgentState


def prompt_json(value: Any) -> str:
    """Preserve Japanese text and field order while omitting indentation."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def feedback_context(record: dict) -> dict:
    """Omit category entries from the prompt only when they duplicate structured feedback."""
    items = record.get("feedback_items")
    if not isinstance(items, list) or not all(isinstance(item, dict) and "text" in item for item in items):
        return record
    fields = {
        "concerns": "concern",
        "conditions": "condition",
        "evidence_gaps": "evidence_gap",
        "critical_challenges": "critical_challenge",
        "unverified_assumptions": "unverified_assumption",
        "missing_evidence": "missing_evidence",
        "failure_scenarios": "failure_scenario",
        "revision_requests": "revision_request",
    }
    # Include findings from older records that only stored items by category.
    result = record.copy()
    for key, category in fields.items():
        if key in result and result[key] == [item["text"] for item in items if item.get("category") == category]:
            del result[key]
    return result


def reviews_context(state: AgentState) -> str:
    """Pass specialist assessments in order with their retrieval status."""
    return prompt_json([feedback_context(review) for review in state["evaluations"]])


def evidence_ids(state: AgentState) -> set[str]:
    """Return the set of evidence IDs present in state."""
    return {str(item.get("id")) for item in state.get("evidence", []) if item.get("id")}


def option_ids(state: AgentState) -> set[str]:
    """Return the set of option IDs present in state."""
    return {str(item.get("id")) for item in state.get("options", []) if item.get("id")}


def human_directives_prompt_context(state: AgentState) -> str:
    """Serialize the instruction history and the latest-instruction precedence rule for the prompt."""
    context = human_directives_context(state)
    return prompt_json(context) if context else "なし"


def research_backlog_context(state: AgentState) -> str:
    """Prioritize unchecked requests and retain only recent checked requests in prompt JSON."""
    backlog = [dict(item) for item in state.get("research_backlog", [])]
    # Keep full research history in state but limit answered requests in the prompt to reduce prefill.
    active = [item for item in backlog if item.get("status") != "answered"][-6:]
    answered = [item for item in backlog if item.get("status") == "answered"][-2:]
    selected = active + answered
    return prompt_json(selected) if selected else "なし"
