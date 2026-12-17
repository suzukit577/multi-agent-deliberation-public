"""Review PanelとChallengerが共有するFeedback Item出力契約を定義する"""

from collections.abc import Iterable
from typing import Any, Literal

from pydantic import BaseModel, Field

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
    """単一の指摘と、提案修正が必要かを構造化して返す"""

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
    """LLM出力を許可済み分類・参照ID・上限へ正規化する"""
    normalized: list[dict[str, Any]] = []
    for item in list(items)[:limit]:
        category = str(item.get("category", ""))
        text = clean_text(item.get("text"), settings.max_deliberation_chars)
        if category not in allowed_categories or not text:
            continue
        severity = str(item.get("severity", "medium"))
        severity = severity if severity in {"high", "medium", "low"} else "medium"
        # lowは改善候補として記録するが、追加のLLM呼び出しを発生させない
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
