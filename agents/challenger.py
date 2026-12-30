"""Challenge the assumptions, evidence and failure conditions behind the recommendation."""

import logging
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from agents.common import invoke_structured
from agents.feedback_models import FeedbackItemOutput, normalize_feedback_outputs
from deliberation.context import (
    evidence_ids,
    feedback_context,
    human_directives_prompt_context,
    prompt_json,
    research_backlog_context,
    reviews_context,
)
from deliberation.issues import issue_ids
from deliberation.state import AgentState
from llm.provider_errors import raise_for_fatal_provider_error
from settings import settings
from utils.llm_metrics import failed_metrics
from utils.output_guard import clean_items, clean_text
from utils.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


class IssueAssessmentOutput(BaseModel):
    """Assess whether a revision resolves an existing issue."""

    model_config = ConfigDict(json_schema_extra={"description": "既存論点が修正版で解消されたかを検証する出力"})

    issue_id: str
    status: Literal["open", "resolved", "accepted_risk"] = "open"
    assessment: str


class ChallengeOutput(BaseModel):
    """Separate support for a recommendation from material objections."""

    model_config = ConfigDict(json_schema_extra={"description": "推奨案に対する支持点と重大な反論を分離した出力"})

    valid_points: list[str] = Field(default_factory=list)
    feedback_items: list[FeedbackItemOutput] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    issue_assessments: list[IssueAssessmentOutput] = Field(default_factory=list)


def build_challenger_input_prompt(state: AgentState) -> dict[str, str]:
    """Return the Challenger input shared by the UI and the model call."""
    return {
        "system": load_prompt("challenger_system"),
        "user": load_prompt("challenger_user").format(
            brief=prompt_json(state["brief"]),
            strategy=prompt_json({"options": state["options"], **state["strategy"]}),
            evaluations=reviews_context(state),
            evidence=prompt_json(state["evidence"]),
            research_backlog=research_backlog_context(state),
            issue_ledger=prompt_json(state["issue_ledger"]),
            previous_challenge=prompt_json(feedback_context(state["challenge"])) if state["challenge"] else "なし",
            feedback=human_directives_prompt_context(state),
        ),
    }


def run_challenger(llm, state: AgentState) -> tuple[dict, dict]:
    """Return the normalized challenge and model metrics."""
    prompt = build_challenger_input_prompt(state)
    data: dict[str, Any]
    try:
        parsed, metrics = invoke_structured(llm, ChallengeOutput, prompt["system"], prompt["user"])
        data = parsed.model_dump() if parsed else {}
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        logger.warning("Challenger output failed: %s", exc)
        data = {
            "feedback_items": [
                {
                    "category": "missing_evidence",
                    "text": "The critic’s review failed. A person needs to check the proposal.",
                    "severity": "high",
                    "requires_revision": False,
                }
            ]
        }
        metrics = failed_metrics()
    result: dict[str, Any] = {"valid_points": clean_items(data.get("valid_points"), 4, settings.max_deliberation_chars)}
    valid_evidence = evidence_ids(state)
    feedback = normalize_feedback_outputs(
        data.get("feedback_items", []),
        allowed_categories={
            "critical_challenge",
            "unverified_assumption",
            "missing_evidence",
            "failure_scenario",
            "revision_request",
        },
        valid_options={str(item.get("id")) for item in state.get("options", [])},
        valid_evidence=valid_evidence,
    )
    category_fields = {
        "critical_challenges": "critical_challenge",
        "unverified_assumptions": "unverified_assumption",
        "missing_evidence": "missing_evidence",
        "failure_scenarios": "failure_scenario",
        "revision_requests": "revision_request",
    }
    # Provide read-only views by category for the existing Facilitator and Decision Editor contracts.
    result.update({
        key: [item["text"] for item in feedback if item["category"] == category]
        for key, category in category_fields.items()
    })
    result["feedback_items"] = feedback
    result["evidence_ids"] = [item for item in data.get("evidence_ids", []) if item in valid_evidence]
    valid_issues = issue_ids(state)
    result["issue_assessments"] = [
        {
            "issue_id": item.get("issue_id"),
            "status": item.get("status", "open"),
            "assessment": clean_text(item.get("assessment"), settings.max_deliberation_chars),
        }
        for item in data.get("issue_assessments", [])[: settings.max_tracked_issues]
        if item.get("issue_id") in valid_issues and clean_text(item.get("assessment"), settings.max_deliberation_chars)
    ]
    # An empty result could pass validation. Flag the missing assessment explicitly.
    if not any(result[key] for key in ("valid_points", "critical_challenges", "missing_evidence")):
        fallback = {
            "category": "missing_evidence",
            "text": clean_text("The critic could not identify the information needed to test the proposal.", 100),
            "severity": "medium",
            "requires_revision": False,
            "affected_option_ids": [],
            "evidence_ids": [],
        }
        result["feedback_items"] = [fallback]
        result["missing_evidence"] = [fallback["text"]]
    return result, metrics
