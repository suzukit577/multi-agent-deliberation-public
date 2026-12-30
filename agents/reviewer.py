"""Evaluate the proposal independently from each selected perspective in parallel."""

import logging

from langchain_core.runnables.config import ContextThreadPoolExecutor
from pydantic import BaseModel, ConfigDict, Field

from agents.common import invoke_structured
from agents.feedback_models import FeedbackItemOutput, normalize_feedback_outputs
from deliberation.context import (
    evidence_ids,
    human_directives_prompt_context,
    option_ids,
    prompt_json,
    research_backlog_context,
)
from deliberation.roles import PERSPECTIVES, Perspective
from deliberation.state import AgentState
from llm.provider_errors import raise_for_fatal_provider_error
from settings import settings
from utils.llm_metrics import failed_metrics
from utils.output_guard import clean_text
from utils.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


class ReviewOutput(BaseModel):
    """Assessment of the options from one specialist perspective."""

    model_config = ConfigDict(json_schema_extra={"description": "1つの専門視点から見た選択肢評価"})

    assessment: str = ""
    supported_option_ids: list[str] = Field(default_factory=list)
    feedback_items: list[FeedbackItemOutput] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


def build_reviewer_input_prompt(state: AgentState, perspective: Perspective) -> dict[str, str]:
    """Return system and user prompts for a specialist perspective."""
    return {
        "system": load_prompt("reviewer_system").format(
            perspective_label=perspective.label, mandate=perspective.mandate
        ),
        "user": load_prompt("reviewer_user").format(
            brief=prompt_json(state["brief"]),
            options=prompt_json({"options": state["options"], **state["strategy"]}),
            evidence=prompt_json(state["evidence"]),
            research_backlog=research_backlog_context(state),
            feedback=human_directives_prompt_context(state),
        ),
    }


def _run_one(llm, state: AgentState, perspective: Perspective) -> tuple[dict, dict]:
    """Run one specialist review and return its normalized assessment and metrics."""
    prompt = build_reviewer_input_prompt(state, perspective)
    try:
        parsed, metrics = invoke_structured(
            llm,
            ReviewOutput,
            prompt["system"],
            prompt["user"],
            config={"run_name": f"reviewer:{perspective.id}", "tags": [f"reviewer:{perspective.id}"]},
        )
        data = parsed.model_dump() if parsed else {}
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        logger.warning("Reviewer %s failed: %s", perspective.id, exc)
        data = {}
        metrics = failed_metrics()
    status = "ok" if data else ("incomplete" if metrics.get("output_incomplete") else "fallback")
    valid_options = option_ids(state)
    valid_evidence = evidence_ids(state)
    feedback = normalize_feedback_outputs(
        data.get("feedback_items", []),
        allowed_categories={"concern", "condition", "evidence_gap"},
        valid_options=valid_options,
        valid_evidence=valid_evidence,
    )
    return {
        "perspective_id": perspective.id,
        "perspective_label": perspective.label,
        "status": status,
        "assessment": clean_text(data.get("assessment"), settings.max_deliberation_chars),
        "supported_option_ids": [item for item in data.get("supported_option_ids", []) if item in valid_options],
        # Derive the category arrays for display and synthesis from the same feedback_items.
        "concerns": [item["text"] for item in feedback if item["category"] == "concern"],
        "conditions": [item["text"] for item in feedback if item["category"] == "condition"],
        "evidence_gaps": [item["text"] for item in feedback if item["category"] == "evidence_gap"],
        "feedback_items": feedback,
        "evidence_ids": [item for item in data.get("evidence_ids", []) if item in valid_evidence],
    }, metrics


def run_review_panel(llm, state: AgentState) -> tuple[list[dict], list[dict]]:
    """Run selected reviews in parallel and return assessments and metrics in input order."""
    ids = state["brief"].get("selected_perspectives", [])[: state["reviewer_count"]]
    perspectives = [PERSPECTIVES[item] for item in ids if item in PERSPECTIVES]
    if not perspectives:
        perspectives = [PERSPECTIVES["operations"], PERSPECTIVES["risk"]]
    # Reviewers read the same fixed state and can run in parallel to avoid serial waits.
    # Propagate LangChain context to link concurrent review streams and traces to the parent run.
    with ContextThreadPoolExecutor(max_workers=len(perspectives), thread_name_prefix="review-panel") as executor:
        results = list(executor.map(lambda item: _run_one(llm, state, item), perspectives))
    return [item[0] for item in results], [item[1] for item in results]
