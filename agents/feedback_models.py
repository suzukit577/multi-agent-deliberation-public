"""Define the Feedback Item contract shared by the Review Panel and Challenger."""

from collections.abc import Iterable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from settings import settings
from utils.output_guard import clean_items, clean_text

FeedbackCategory = Literal[
    "concern",
    "condition",
    "evidence_gap",
    "critical_challenge",
    "unverified_assumption",
    "missing_evidence",
    "failure_scenario",
    "revision_request",
]
FeedbackSeverity = Literal["high", "medium", "low"]


class FeedbackItemOutput(BaseModel):
    """Describe one finding and whether it requires a proposal change."""

    model_config = ConfigDict(json_schema_extra={"description": "単一の指摘と、提案修正が必要かを構造化して返す"})

    category: FeedbackCategory
    text: str
    severity: FeedbackSeverity = "medium"
    requires_revision: bool = False
    affected_option_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


def normalize_feedback_outputs(
    items: Iterable[dict[str, Any]],
    *,
    allowed_categories: set[str],
    valid_options: set[str],
    valid_evidence: set[str],
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Restrict generated categories, reference IDs and field sizes to their allowed values."""
    normalized: list[dict[str, Any]] = []
    for item in list(items)[:limit]:
        category = str(item.get("category", ""))
        text = clean_text(item.get("text"), settings.max_deliberation_chars)
        if category not in allowed_categories or not text:
            continue
        severity = str(item.get("severity", "medium"))
        severity = severity if severity in {"high", "medium", "low"} else "medium"
        # Keep low-priority items as possible improvements without triggering more model calls.
        requires_revision = bool(item.get("requires_revision")) and severity != "low"
        normalized.append({
            "category": category,
            "text": text,
            "severity": severity,
            "requires_revision": requires_revision,
            "affected_option_ids": [
                value
                for value in clean_items(item.get("affected_option_ids"), settings.max_options, 32)
                if value in valid_options
            ],
            "evidence_ids": [
                value
                for value in clean_items(item.get("evidence_ids"), settings.max_evidence_total, 32)
                if value in valid_evidence
            ],
        })
    return normalized
