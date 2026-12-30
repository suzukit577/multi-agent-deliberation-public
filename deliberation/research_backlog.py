"""Manage research request IDs, priorities and completion based on evidence."""

from typing import Any

from deliberation.ids import id_sort_key, next_id
from deliberation.state import AgentState
from settings import settings
from utils.output_guard import clean_items, clean_text

_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def initialize_research_backlog(brief: dict[str, Any], *, search_enabled: bool = True) -> list[dict]:
    """Turn research questions from the approved brief into initial pending requests."""
    questions = clean_items(
        brief.get("research_questions"),
        settings.max_research_requests,
        settings.max_brief_item_chars,
    )
    requests: list[dict] = []
    for question in questions:
        requests.append(
            _request(
                request_id=next_id("RQ", (item.get("id") for item in requests)),
                question=question,
                reason="Research question approved in the Decision Brief",
                priority="medium",
                created_cycle=0,
            )
        )
    return requests if search_enabled else mark_pending_unresolved(requests)


def pending_research_requests(state: AgentState) -> list[dict]:
    """Select one pass of pending requests by priority, cycle recency and ID."""
    pending = [dict(item) for item in state.get("research_backlog", []) if item.get("status") == "pending"]
    pending.sort(
        key=lambda item: (
            _PRIORITY_ORDER.get(str(item.get("priority", "medium")), 1),
            -int(item.get("created_cycle", 0)),
            id_sort_key("RQ", item.get("id")),
        )
    )
    return pending[: settings.max_research_requests_per_pass]


def merge_research_requests(state: AgentState, requests: list[dict[str, Any]]) -> list[dict]:
    """Add distinct research requests to the backlog and retain existing IDs."""
    backlog = [dict(item) for item in state.get("research_backlog", [])]
    by_question = {_question_key(item.get("question")): item for item in backlog}
    valid_issues = {str(item.get("id", "")) for item in state.get("issue_ledger", [])}
    valid_feedback = {str(item.get("id", "")) for item in state.get("feedback_items", [])}
    for raw in requests[: settings.max_new_research_requests_per_cycle]:
        question = clean_text(raw.get("question"), settings.max_brief_item_chars)
        if not question:
            continue
        issue_ids = [item for item in clean_items(raw.get("issue_ids"), 4, 32) if item in valid_issues]
        feedback_ids = [item for item in clean_items(raw.get("feedback_ids"), 6, 32) if item in valid_feedback]
        key = _question_key(question)
        if existing := by_question.get(key):
            # Reopen only matching unverified questions so answered searches need no repetition.
            if existing.get("status") == "unresolved":
                existing["status"] = "pending"
                existing["created_cycle"] = state.get("deliberation_cycles", 0) + 1
            priority = str(raw.get("priority", "medium"))
            if _PRIORITY_ORDER.get(priority, 1) < _PRIORITY_ORDER.get(str(existing.get("priority", "medium")), 1):
                existing["priority"] = priority
            existing["issue_ids"] = _union(existing.get("issue_ids", []), issue_ids, 4)
            existing["feedback_ids"] = _union(existing.get("feedback_ids", []), feedback_ids, 6)
            continue
        if len(backlog) >= settings.max_research_requests:
            break
        priority = str(raw.get("priority", "medium"))
        item = _request(
            request_id=next_id("RQ", (item.get("id") for item in backlog)),
            question=question,
            reason=clean_text(raw.get("reason"), settings.max_deliberation_chars),
            priority=priority if priority in _PRIORITY_ORDER else "medium",
            created_cycle=state.get("deliberation_cycles", 0) + 1,
            issue_ids=issue_ids,
            feedback_ids=feedback_ids,
        )
        backlog.append(item)
        by_question[key] = item
    return backlog


def research_requests_for_human_targets(state: AgentState, target_issue_ids: list[str]) -> list[dict]:
    """Create user-requested research tasks only for selected issues that lack evidence."""
    targets = set(target_issue_ids)
    return [
        {
            "question": item.get("issue", ""),
            "reason": "Open issue selected by the human reviewer for another round",
            "priority": "high",
            "issue_ids": [item.get("id", "")],
            "feedback_ids": [],
        }
        for item in state.get("issue_ledger", [])
        if item.get("id") in targets and not item.get("evidence_ids")
    ]


def complete_research_requests(
    backlog: list[dict], active_ids: list[str], evidence: list[dict], research_pass: int
) -> list[dict]:
    """Mark relevant requests answered or unresolved using evidence references from this pass."""
    evidence_by_request: dict[str, list[str]] = {item: [] for item in active_ids}
    for item in evidence:
        for request_id in item.get("research_question_ids", []):
            if request_id in evidence_by_request:
                evidence_by_request[request_id].append(str(item.get("id", "")))
    updated: list[dict] = []
    for item in backlog:
        request_id = str(item.get("id", ""))
        if request_id not in evidence_by_request:
            updated.append(dict(item))
            continue
        evidence_ids = [value for value in evidence_by_request[request_id] if value]
        updated.append({
            **item,
            "status": "answered" if evidence_ids else "unresolved",
            "evidence_ids": _union(item.get("evidence_ids", []), evidence_ids, settings.max_evidence_total),
            "last_research_pass": research_pass,
        })
    return updated


def mark_pending_unresolved(backlog: list[dict]) -> list[dict]:
    """Keep unverified requests visible in the UI and artifacts when search becomes unavailable."""
    return [{**item, "status": "unresolved"} if item.get("status") == "pending" else dict(item) for item in backlog]


def _request(
    *,
    request_id: str,
    question: str,
    reason: str,
    priority: str,
    created_cycle: int,
    issue_ids: list[str] | None = None,
    feedback_ids: list[str] | None = None,
) -> dict:
    """Build a pending research request with the shared fields."""
    return {
        "id": request_id,
        "question": question,
        "reason": reason,
        "priority": priority,
        "status": "pending",
        "issue_ids": issue_ids or [],
        "feedback_ids": feedback_ids or [],
        "evidence_ids": [],
        "created_cycle": created_cycle,
    }


def _question_key(value: object) -> str:
    """Return a comparison key that ignores superficial differences in wording."""
    return " ".join(str(value or "").strip().casefold().split())


def _union(left: list, right: list, limit: int) -> list[str]:
    """Remove duplicate IDs in input order."""
    return list(dict.fromkeys(str(item) for item in [*left, *right] if item))[:limit]
