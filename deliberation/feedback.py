"""Feedback ItemのID付与、返信要否、応答充足を決定論的に管理する"""

from collections.abc import Iterable
from typing import Any

from deliberation.ids import id_sort_key, next_id
from deliberation.state import AgentState
from settings import settings
from utils.output_guard import clean_items, clean_text

_MAX_FEEDBACK_RESPONSES = 32
_ACTIONABLE_SEVERITIES = frozenset({"high", "medium"})


def feedback_ids(state: AgentState) -> set[str]:
    """stateに存在するFeedback IDだけを集合で返す"""
    return {str(item.get("id")) for item in state.get("feedback_items", []) if item.get("id")}


def build_feedback_items(state: AgentState, challenge: dict[str, Any], turns: list[dict]) -> list[dict]:
    """現在cycleのreviewとchallengeを安定ID付きFeedback Itemへ変換する"""
    cycle = state.get("deliberation_cycles", 0) + 1
    visible_turn_ids = {str(turn.get("id", "")) for turn in turns}
    # 発言履歴と寿命を揃え、表示中のFeedback参照だけが先に欠落する状態を避ける
    retained = [
        dict(item)
        for item in state.get("feedback_items", [])
        if item.get("cycle") != cycle and str(item.get("source_turn_id", "")) in visible_turn_ids
    ]
    used_ids = {str(item.get("id", "")) for item in retained}
    current: list[dict] = []

    reviewer_turns = {
        str(turn.get("speaker_label", "")): str(turn.get("id", ""))
        for turn in turns
        if turn.get("cycle") == cycle and turn.get("speaker") == "review_panel"
    }
    for evaluation in state.get("evaluations", []):
        label = str(evaluation.get("perspective_label", "Expert review"))
        for item in evaluation.get("feedback_items", []):
            feedback_id = next_id("F", used_ids)
            used_ids.add(feedback_id)
            current.append(
                _feedback_item(
                    item,
                    feedback_id=feedback_id,
                    cycle=cycle,
                    source="review_panel",
                    source_label=label,
                    source_turn_id=reviewer_turns.get(label, ""),
                )
            )

    challenge_turn_id = next(
        (
            str(turn.get("id", ""))
            for turn in reversed(turns)
            if turn.get("cycle") == cycle and turn.get("speaker") == "challenger"
        ),
        "",
    )
    for item in challenge.get("feedback_items", []):
        feedback_id = next_id("F", used_ids)
        used_ids.add(feedback_id)
        current.append(
            _feedback_item(
                item,
                feedback_id=feedback_id,
                cycle=cycle,
                source="challenger",
                source_label="Critic",
                source_turn_id=challenge_turn_id,
            )
        )
    return retained + current


def attach_feedback_ids(turns: list[dict], feedback_items: list[dict]) -> list[dict]:
    """提起元turnへFeedback IDを付け、UIから発言と指摘を相互参照できるようにする"""
    by_turn: dict[str, list[str]] = {}
    for item in feedback_items:
        source_turn_id = str(item.get("source_turn_id", ""))
        if source_turn_id:
            by_turn.setdefault(source_turn_id, []).append(str(item.get("id", "")))
    return [{**turn, "feedback_ids": by_turn.get(str(turn.get("id", "")), [])} for turn in turns]


def actionable_feedback_items(state: AgentState) -> list[dict]:
    """現在cycleで提案修正を要求するhigh・mediumの指摘だけを返す"""
    cycle = state.get("deliberation_cycles", 0) + 1
    return [
        item
        for item in state.get("feedback_items", [])
        if item.get("cycle") == cycle
        and item.get("requires_revision") is True
        and item.get("severity") in _ACTIONABLE_SEVERITIES
    ]


def normalize_feedback_responses(
    state: AgentState, responses: Iterable[dict[str, Any]], valid_option_ids: set[str]
) -> tuple[list[dict], dict]:
    """Strategist回答を対象Feedbackへ照合し、未回答IDを監査結果として返す"""
    required = {str(item.get("id")) for item in actionable_feedback_items(state)}
    normalized: list[dict] = []
    answered: set[str] = set()
    for item in list(responses)[:_MAX_FEEDBACK_RESPONSES]:
        feedback_id = str(item.get("feedback_id", ""))
        response = clean_text(item.get("response"), settings.max_deliberation_chars)
        if feedback_id not in required or feedback_id in answered or not response:
            continue
        answered.add(feedback_id)
        normalized.append({
            "feedback_id": feedback_id,
            "response": response,
            "change": clean_text(item.get("change"), settings.max_deliberation_chars),
            "affected_option_ids": [
                value
                for value in clean_items(item.get("affected_option_ids"), settings.max_options, 32)
                if value in valid_option_ids
            ],
        })
    unanswered = sorted(required - answered, key=lambda value: id_sort_key("F", value))
    return normalized, {
        "status": "complete" if not unanswered else "incomplete",
        "required_ids": sorted(required, key=lambda value: id_sort_key("F", value)),
        "answered_ids": sorted(answered, key=lambda value: id_sort_key("F", value)),
        "unanswered_ids": unanswered,
    }


def _feedback_item(
    item: dict[str, Any],
    *,
    feedback_id: str,
    cycle: int,
    source: str,
    source_label: str,
    source_turn_id: str,
) -> dict:
    """Agent内の局所的な指摘へworkflow共通metadataを付与する"""
    return {
        "id": feedback_id,
        "cycle": cycle,
        "source": source,
        "source_label": source_label,
        "source_turn_id": source_turn_id,
        "category": str(item.get("category", "")),
        "text": clean_text(item.get("text"), settings.max_deliberation_chars),
        "severity": str(item.get("severity", "medium")),
        "requires_revision": bool(item.get("requires_revision")),
        "affected_option_ids": clean_items(item.get("affected_option_ids"), settings.max_options, 32),
        "evidence_ids": clean_items(item.get("evidence_ids"), settings.max_evidence_total, 32),
    }
