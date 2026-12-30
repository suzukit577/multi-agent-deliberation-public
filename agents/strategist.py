"""Develop evidence-based options and a provisional recommendation."""

import logging

from agents.common import invoke_structured
from agents.strategist_models import StrategyOutput
from deliberation.context import (
    evidence_ids,
    feedback_context,
    human_directives_prompt_context,
    option_ids,
    prompt_json,
    research_backlog_context,
    reviews_context,
)
from deliberation.feedback import actionable_feedback_items, normalize_feedback_responses
from deliberation.ids import next_id
from deliberation.issues import issue_ids
from deliberation.state import AgentState
from llm.provider_errors import raise_for_fatal_provider_error
from settings import settings
from utils.llm_metrics import failed_metrics
from utils.output_guard import clean_items, clean_text
from utils.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


def _build_strategist_input_prompt(state: AgentState, user_prompt: str) -> dict[str, str]:
    """Build the Strategist input shared by proposal and rebuttal steps."""
    current_cycle = state.get("deliberation_cycles", 0) + 1
    # Limit the prompt to this cycle's contributions while preserving reply relationships.
    relevant_turns = [item for item in state.get("deliberation_turns", []) if item.get("cycle") == current_cycle][-6:]
    return {
        "system": load_prompt("strategist_system").format(max_options=settings.max_options),
        "user": load_prompt(user_prompt).format(
            brief=prompt_json(state["brief"]),
            research_summary=state["research_summary"] or "外部調査なし",
            evidence=prompt_json(state["evidence"]),
            research_backlog=research_backlog_context(state),
            previous_options=prompt_json({"options": state["options"], **state["strategy"]})
            if state["options"]
            else "なし",
            previous_synthesis=prompt_json(state["synthesis"]) if state["synthesis"] else "なし",
            previous_challenge=prompt_json(feedback_context(state["challenge"])) if state["challenge"] else "なし",
            evaluations=reviews_context(state),
            feedback_items=prompt_json(actionable_feedback_items(state)),
            relevant_turns=prompt_json(relevant_turns),
            issue_ledger=prompt_json(state["issue_ledger"]),
            feedback=human_directives_prompt_context(state),
        ),
    }


def build_strategist_input_prompt(state: AgentState) -> dict[str, str]:
    """Return the initial Strategist input shared by the UI and the model call."""
    return _build_strategist_input_prompt(state, "strategist_user")


def build_strategist_response_input_prompt(state: AgentState) -> dict[str, str]:
    """Return the Strategist input for responding to this cycle's reviews and challenges."""
    return _build_strategist_input_prompt(state, "strategist_response_user")


def _fallback_options(state: AgentState) -> tuple[list[dict], dict]:
    """Return two conservative options so comparison can continue after a failure."""
    if state["options"]:
        # A later generation failure must leave the reviewed options intact.
        return [dict(item) for item in state["options"]], {
            **state["strategy"],
            "status": "fallback",
        }
    options = [
        {
            "id": "O1",
            "name": "Keep the current approach and investigate",
            "summary": "Continue current operations and resolve open questions before deciding.",
            "advantages": ["Avoids irreversible changes"],
            "drawbacks": ["May delay improvements"],
            "conditions": ["Set a deadline for the review and name the decision maker"],
            "evidence_ids": [],
        },
        {
            "id": "O2",
            "name": "Run a limited pilot",
            "summary": "Limit the scope and duration of the pilot. Measure the results before making a final decision.",
            "advantages": ["Collects real data while limiting the impact"],
            "drawbacks": ["Takes time to design and evaluate"],
            "conditions": ["Define success metrics, stopping conditions and responsibilities"],
            "evidence_ids": [],
        },
    ]
    _, audit = normalize_feedback_responses(state, [], {item["id"] for item in options})
    return options, {
        "status": "fallback",
        "recommended_option_id": "O2",
        "comparison_summary": state["brief"].get("success_state", ""),
        "issue_responses": [],
        "feedback_responses": [],
        "feedback_response_audit": audit,
        "revision_summary": [],
    }


def _normalize_strategy(parsed: StrategyOutput, state: AgentState) -> tuple[list[dict], dict]:
    """Assign deterministic option IDs and evidence references and enforce count and length limits."""
    valid_evidence = evidence_ids(state)
    previous_by_name = {clean_text(item.get("name"), 100): str(item.get("id")) for item in state["options"]}
    reserved_ids = {str(item.get("id")) for item in state["options"] if item.get("id")}
    used_ids: set[str] = set()
    options: list[dict] = []
    for item in parsed.options[: settings.max_options]:
        name = clean_text(item.name, 100)
        if not name:
            continue
        option_id = item.option_id if item.option_id in reserved_ids else previous_by_name.get(name, "")
        if not option_id or option_id in used_ids:
            option_id = next_id("O", reserved_ids | used_ids)
        used_ids.add(option_id)
        options.append({
            "id": option_id,
            "name": name,
            "summary": clean_text(item.summary, settings.max_deliberation_chars),
            "advantages": clean_items(item.advantages, settings.max_option_items, settings.max_deliberation_chars),
            "drawbacks": clean_items(item.drawbacks, settings.max_option_items, settings.max_deliberation_chars),
            "conditions": clean_items(item.conditions, settings.max_option_items, settings.max_deliberation_chars),
            "evidence_ids": [value for value in item.evidence_ids if value in valid_evidence],
        })
    if len(options) < 2:
        return _fallback_options(state)
    recommended = next(
        (item["id"] for item in options if item["name"] == clean_text(parsed.recommended_option_name, 100)),
        options[0]["id"],
    )
    valid_issues = issue_ids(state)
    current_option_ids = {item["id"] for item in options}
    issue_responses = [
        {
            "issue_id": item.issue_id,
            "response": clean_text(item.response, settings.max_deliberation_chars),
            "change": clean_text(item.change, settings.max_deliberation_chars),
            "affected_option_ids": [value for value in item.affected_option_ids if value in current_option_ids],
        }
        for item in parsed.issue_responses[: settings.max_tracked_issues]
        if item.issue_id in valid_issues and clean_text(item.response, settings.max_deliberation_chars)
    ]
    feedback_responses, feedback_response_audit = normalize_feedback_responses(
        state,
        [item.model_dump() for item in parsed.feedback_responses],
        current_option_ids,
    )
    return options, {
        "status": "ok",
        "recommended_option_id": recommended,
        "comparison_summary": clean_text(parsed.comparison_summary, settings.max_deliberation_chars),
        "issue_responses": issue_responses,
        "feedback_responses": feedback_responses,
        "feedback_response_audit": feedback_response_audit,
        "revision_summary": clean_items(
            parsed.revision_summary, settings.max_option_items, settings.max_deliberation_chars
        ),
    }


def run_strategist(llm, state: AgentState) -> tuple[list[dict], dict, dict]:
    """Return normalized options, the provisional recommendation and model metrics."""
    prompt = build_strategist_input_prompt(state)
    try:
        parsed, metrics = invoke_structured(llm, StrategyOutput, prompt["system"], prompt["user"])
        if parsed is None:
            options, strategy = _fallback_options(state)
        else:
            options, strategy = _normalize_strategy(parsed, state)
        return options, strategy, metrics
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        logger.warning("Strategist output failed: %s", exc)
        options, strategy = _fallback_options(state)
        return options, strategy, failed_metrics()


def run_strategist_response(llm, state: AgentState) -> tuple[list[dict], dict, dict]:
    """Return revised options, responses to reviews and challenges, and metrics."""
    prompt = build_strategist_response_input_prompt(state)
    try:
        parsed, metrics = invoke_structured(llm, StrategyOutput, prompt["system"], prompt["user"])
        if parsed is None:
            return state["options"], _response_failure_strategy(state), metrics
        options, strategy = _normalize_strategy(parsed, state)
        return options, strategy, metrics
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        # Preserve the proposal on failure so the Facilitator can still weigh it against the challenges.
        logger.warning("Strategist response failed: %s", exc)
        return state["options"], _response_failure_strategy(state), failed_metrics()


def _response_failure_strategy(state: AgentState) -> dict:
    """Preserve the proposal and record unanswered required feedback in the audit state."""
    _, audit = normalize_feedback_responses(state, [], option_ids(state))
    return {
        **state["strategy"],
        "status": "fallback",
        "feedback_responses": [],
        "feedback_response_audit": audit,
    }
