"""Manage a bounded display history of contributions and replies."""

from collections.abc import Iterable
from typing import Literal, cast

from deliberation.ids import next_id
from deliberation.state import AgentState
from settings import settings
from utils.output_guard import clean_items, clean_text, summarize_text

TurnKind = Literal["evidence", "proposal", "review", "challenge", "response", "synthesis", "human"]
_TURN_KINDS = frozenset({"evidence", "proposal", "review", "challenge", "response", "synthesis", "human"})
_MAX_TURNS = 48


def latest_turn_id(state: AgentState, speakers: Iterable[str], cycle: int | None = None) -> str:
    """Return the latest turn ID for the given speaker and cycle."""
    allowed = set(speakers)
    for turn in reversed(state.get("deliberation_turns", [])):
        if str(turn.get("speaker", "")) in allowed and (cycle is None or turn.get("cycle") == cycle):
            return str(turn.get("id", ""))
    return ""


def append_turn(
    state: AgentState,
    *,
    speaker: str,
    speaker_label: str,
    recipients: Iterable[str],
    kind: TurnKind,
    content: str,
    reply_to_ids: Iterable[str] = (),
    research_request_ids: Iterable[str] = (),
    feedback_ids: Iterable[str] = (),
    issue_ids: Iterable[str] = (),
    evidence_ids: Iterable[str] = (),
    cycle: int | None = None,
) -> list[dict]:
    """Validate references and append a turn without mutating the existing history."""
    current = [dict(item) for item in state.get("deliberation_turns", [])]
    body = summarize_text(content, settings.max_deliberation_chars)
    if not body:
        return current

    known_turns = {str(item.get("id", "")) for item in current}
    known_research = {str(item.get("id", "")) for item in state.get("research_backlog", [])}
    known_issues = {str(item.get("id", "")) for item in state.get("issue_ledger", [])}
    known_evidence = {str(item.get("id", "")) for item in state.get("evidence", [])}
    known_feedback = {str(item.get("id", "")) for item in state.get("feedback_items", [])}
    turn = {
        "id": next_id("T", known_turns),
        "cycle": max(0, cycle if cycle is not None else state.get("deliberation_cycles", 0) + 1),
        "speaker": clean_text(speaker, 64),
        "speaker_label": clean_text(speaker_label, 100),
        "recipients": clean_items(list(recipients), 6, 64),
        "kind": cast(TurnKind, kind if kind in _TURN_KINDS else "review"),
        "reply_to_ids": [value for value in clean_items(list(reply_to_ids), 8, 32) if value in known_turns],
        "research_request_ids": [
            value for value in clean_items(list(research_request_ids), 8, 32) if value in known_research
        ],
        "feedback_ids": [value for value in clean_items(list(feedback_ids), 8, 32) if value in known_feedback],
        "issue_ids": [value for value in clean_items(list(issue_ids), 8, 32) if value in known_issues],
        "evidence_ids": [value for value in clean_items(list(evidence_ids), 8, 32) if value in known_evidence],
        "content": body,
    }
    # Limit the display history to the latest _MAX_TURNS turns and preserve structured state.
    return (current + [turn])[-_MAX_TURNS:]


def strategy_turn_content(options: list[dict], strategy: dict, prefix: str) -> str:
    """Format the provisional recommendation and comparison rationale as one readable turn."""
    recommended_id = str(strategy.get("recommended_option_id", ""))
    recommended = next((item for item in options if item.get("id") == recommended_id), {})
    name = clean_text(recommended.get("name"), 100) or "No recommendation yet"
    parts = [f"{prefix}: {name}."]
    summary = clean_text(strategy.get("comparison_summary"), settings.max_deliberation_chars)
    if summary:
        parts.append(summary)
    revisions = clean_items(strategy.get("revision_summary"), 3, settings.max_deliberation_chars)
    if revisions:
        parts.append(f"Changes: {' / '.join(revisions)}")
    responses = [
        clean_text(item.get("response"), settings.max_deliberation_chars)
        for item in strategy.get("feedback_responses", [])[:3]
    ]
    if any(responses):
        parts.append(f"Responses to feedback: {' / '.join(item for item in responses if item)}")
    return summarize_text(" ".join(parts), settings.max_deliberation_chars)


def challenge_turn_content(challenge: dict) -> str:
    """Summarize the challenge, prioritizing material objections and handling empty results."""
    parts: list[str] = []
    for label, key in (
        ("Objections", "critical_challenges"),
        ("Requested changes", "revision_requests"),
        ("Missing evidence", "missing_evidence"),
        ("Confirmed points", "valid_points"),
    ):
        values = clean_items(challenge.get(key), 3, settings.max_deliberation_chars)
        if values:
            parts.append(f"{label}: {' / '.join(values)}")
        if len(parts) >= 3:
            break
    return summarize_text(" ".join(parts), settings.max_deliberation_chars) or "No major objections were identified."
