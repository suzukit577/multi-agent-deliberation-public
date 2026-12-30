"""Draft the Decision Brief and synthesize the deliberation."""

import logging

from agents.common import invoke_structured
from agents.facilitator_models import DecisionBriefOutput, SynthesisOutput
from deliberation.context import (
    evidence_ids,
    feedback_context,
    human_directives_prompt_context,
    option_ids,
    prompt_json,
    research_backlog_context,
    reviews_context,
)
from deliberation.feedback import feedback_ids
from deliberation.issues import fallback_issue_updates, issue_ids
from deliberation.roles import PERSPECTIVES, normalize_perspectives
from deliberation.state import AgentState
from llm.provider_errors import raise_for_fatal_provider_error
from settings import settings
from utils.llm_metrics import failed_metrics
from utils.output_guard import clean_items, clean_text
from utils.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


def _fallback_brief(state: AgentState) -> dict:
    """Return a minimal editable Decision Brief when structured output fails."""
    return {
        "decision_statement": state["question"],
        "scope": "Compare feasible options within the supplied context and constraints.",
        "desired_output": "A decision record with a recommendation, reasons, risks and next steps",
        "success_state": "A person can choose the next action after comparing the options against the same criteria.",
        "decision_criteria": ["Expected benefits", "Feasibility", "Key risks"],
        "constraints": state["input_constraints"],
        "research_questions": ["Which external facts or examples could change the decision?"],
        "selected_perspectives": normalize_perspectives([], state["reviewer_count"]),
    }


def _normalize_brief(data: dict, state: AgentState) -> dict:
    """Limit the brief for display and editing and validate specialist perspective IDs."""
    fallback = _fallback_brief(state)
    result = {
        key: clean_text(data.get(key), settings.max_brief_chars) or fallback[key]
        for key in ("decision_statement", "scope", "desired_output", "success_state")
    }
    for key in ("decision_criteria", "constraints", "research_questions"):
        result[key] = (
            clean_items(data.get(key), settings.max_brief_items, settings.max_brief_item_chars) or fallback[key]
        )
    result["selected_perspectives"] = normalize_perspectives(
        data.get("selected_perspectives", []), state["reviewer_count"]
    )
    return result


def build_brief_input_prompt(state: AgentState) -> dict[str, str]:
    """Return the brief prompt shared by the UI and the model call."""
    catalog = "\n".join(f"- {item.id}: {item.label} — {item.mandate}" for item in PERSPECTIVES.values())
    return {
        "system": load_prompt("facilitator_brief_system").format(
            reviewer_count=state["reviewer_count"], perspective_catalog=catalog
        ),
        "user": load_prompt("facilitator_brief_user").format(
            question=state["question"],
            context=state["context"] or "なし",
            constraints="\n".join(state["input_constraints"]) or "なし",
            stakeholders="\n".join(state["stakeholders"]) or "なし",
        ),
    }


def run_brief(llm, state: AgentState) -> tuple[dict, dict]:
    """Return the normalized Decision Brief and model metrics."""
    prompt = build_brief_input_prompt(state)
    try:
        parsed, metrics = invoke_structured(llm, DecisionBriefOutput, prompt["system"], prompt["user"])
        return _normalize_brief(parsed.model_dump(), state) if parsed else _fallback_brief(state), metrics
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        logger.warning("Facilitator brief failed: %s", exc)
        return _fallback_brief(state), failed_metrics()


def build_synthesis_input_prompt(state: AgentState) -> dict[str, str]:
    """Return the synthesis prompt shared by the UI and the model call."""
    return {
        "system": load_prompt("facilitator_synthesis_system").format(
            max_initial_issues=settings.max_initial_issues,
            max_new_issues=settings.max_new_issues_per_cycle,
        ),
        "user": load_prompt("facilitator_synthesis_user").format(
            brief=prompt_json(state["brief"]),
            options=prompt_json({"options": state["options"], **state["strategy"]}),
            evaluations=reviews_context(state),
            challenge=prompt_json(feedback_context(state["challenge"])),
            issue_ledger=prompt_json(state["issue_ledger"]),
            feedback_items=prompt_json(state.get("feedback_items", [])),
            research_backlog=research_backlog_context(state),
            evidence=prompt_json(state["evidence"]),
            deliberation_cycle=state["deliberation_cycles"] + 1,
            remaining_research_passes=max(0, state["max_research_passes"] - state["research_passes"]),
            feedback=human_directives_prompt_context(state),
        ),
    }


def _fallback_synthesis(state: AgentState) -> dict:
    """Keep the provisional recommendation and key objections at the Human Checkpoint if synthesis fails."""
    recommendation_id = str(state.get("strategy", {}).get("recommended_option_id", ""))
    recommended = next(
        (item for item in state["options"] if item.get("id") == recommendation_id),
        state["options"][0] if state["options"] else {},
    )
    missing = clean_items(
        state.get("challenge", {}).get("missing_evidence", []) + state["research_warnings"],
        5,
        settings.max_deliberation_chars,
    )
    return {
        "recommendation_id": recommended.get("id", recommendation_id),
        "recommendation": recommended.get("name", "No recommendation could be confirmed."),
        "rationale": state.get("strategy", {}).get(
            "comparison_summary", "A person needs to review this recommendation."
        ),
        "evidence_ids": recommended.get("evidence_ids", []),
        "agreements": [],
        "tradeoffs": clean_items(recommended.get("drawbacks", []), 5, settings.max_deliberation_chars),
        "open_questions": missing,
        "needs_more_research": bool(missing),
        "research_questions": missing,
        "research_requests": [
            {
                "question": item,
                "reason": "An objection or search warning identified a gap in the evidence.",
                "priority": "high",
                "issue_ids": [],
                "feedback_ids": [],
            }
            for item in missing[: settings.max_new_research_requests_per_cycle]
        ],
        "issue_updates": fallback_issue_updates(state),
        "issue_audit": {},
    }


def run_synthesis(llm, state: AgentState) -> tuple[dict, dict]:
    """Combine reviews and challenges into a recommendation and a decision on further research."""
    prompt = build_synthesis_input_prompt(state)
    try:
        parsed, metrics = invoke_structured(llm, SynthesisOutput, prompt["system"], prompt["user"])
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        # On synthesis failure, preserve progress and let a person edit the provisional recommendation.
        logger.warning("Facilitator synthesis failed: %s", exc)
        return _fallback_synthesis(state), failed_metrics()
    if parsed is None:
        return _fallback_synthesis(state), metrics
    data = parsed.model_dump() if parsed else {}
    valid_options = option_ids(state)
    recommendation_id = str(data.get("recommendation_id", ""))
    if recommendation_id not in valid_options:
        recommendation_id = str(state.get("strategy", {}).get("recommended_option_id", ""))
    valid_evidence = evidence_ids(state)
    valid_issues = issue_ids(state)
    valid_feedback = feedback_ids(state)
    result = {
        "recommendation_id": recommendation_id,
        "recommendation": clean_text(data.get("recommendation"), settings.max_deliberation_chars),
        "rationale": clean_text(data.get("rationale"), settings.max_deliberation_chars),
        "evidence_ids": [item for item in data.get("evidence_ids", []) if item in valid_evidence],
        "agreements": clean_items(data.get("agreements"), 5, settings.max_deliberation_chars),
        "tradeoffs": clean_items(data.get("tradeoffs"), 5, settings.max_deliberation_chars),
        "open_questions": clean_items(data.get("open_questions"), 5, settings.max_deliberation_chars),
        "needs_more_research": bool(data.get("needs_more_research")),
        "research_questions": clean_items(
            data.get("research_questions"), settings.max_brief_items, settings.max_brief_item_chars
        ),
        "research_requests": [
            {
                "question": clean_text(item.question, settings.max_brief_item_chars),
                "reason": clean_text(item.reason, settings.max_deliberation_chars),
                "priority": item.priority,
                "issue_ids": [value for value in item.issue_ids if value in valid_issues],
                "feedback_ids": [value for value in item.feedback_ids if value in valid_feedback],
            }
            for item in parsed.research_requests[: settings.max_new_research_requests_per_cycle]
            if clean_text(item.question, settings.max_brief_item_chars)
        ],
        # An empty list in a valid response means no updates. Preserve that choice.
        "issue_updates": [item.model_dump() for item in parsed.issue_updates],
        "issue_audit": parsed.issue_audit.model_dump(),
    }
    return result, metrics
