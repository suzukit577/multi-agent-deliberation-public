"""Keep a history of checkpoint instructions and prioritize recent ones in prompts."""

from typing import Literal

from deliberation.ids import next_id
from deliberation.state import AgentState
from settings import settings
from utils.output_guard import clean_items, clean_text

_MAX_DIRECTIVES = 8


def append_human_directive(
    state: AgentState,
    instruction: str,
    target_issue_ids: list[str],
    action: Literal["continue", "accept"],
) -> list[dict]:
    """Append each instruction with a sequential audit ID and retain earlier instructions."""
    current = [dict(item) for item in state.get("human_directives", [])]
    text = clean_text(instruction, settings.max_feedback_length)
    if not text:
        return current
    directive = {
        "id": next_id("H", (item.get("id") for item in current)),
        "action": action,
        "instruction": text,
        "target_issue_ids": clean_items(target_issue_ids, settings.max_tracked_issues, 32),
        "created_cycle": state.get("deliberation_cycles", 0),
    }
    return (current + [directive])[-_MAX_DIRECTIVES:]


def human_directives_context(state: AgentState) -> dict:
    """Return a bounded mapping of the latest instruction, earlier conditions and precedence rules."""
    directives = [dict(item) for item in state.get("human_directives", [])]
    if not directives:
        return {}
    issues = {str(item.get("id", "")): item for item in state.get("issue_ledger", [])}
    latest = directives[-1]
    return {
        "priority_rule": "最新の指示を最優先し、過去の指示は最新指示と矛盾しない範囲で継続する。",
        "latest": {
            **latest,
            "target_issues": [issues[item] for item in latest.get("target_issue_ids", []) if item in issues],
        },
        "prior": list(reversed(directives[:-1]))[:3],
    }
