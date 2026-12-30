"""Manage issue IDs, state transitions and limits deterministically."""

from typing import Any

from deliberation.context import evidence_ids, option_ids
from deliberation.ids import next_id
from deliberation.state import AgentState
from settings import settings
from utils.output_guard import clean_items, clean_text

ISSUE_STATUSES = {"open", "resolved", "accepted_risk"}
ISSUE_PRIORITIES = {"high", "medium", "low"}
CROSS_CUTTING_CRITERION = "横断"
UNCLASSIFIED_CRITERION = "未分類"


def issue_ids(state: AgentState) -> set[str]:
    """Return only the issue IDs registered in state."""
    return {str(item.get("id")) for item in state.get("issue_ledger", []) if item.get("id")}


def has_blocking_issues(state: AgentState) -> bool:
    """Check for unresolved high-priority issues that warrant automatic reconsideration."""
    return any(
        item.get("status") == "open" and item.get("priority") == "high" for item in state.get("issue_ledger", [])
    )


def issue_audit_needs_review(state: AgentState) -> bool:
    """Check the issue audit for remaining gaps, overlap or ambiguity."""
    return state.get("issue_audit", {}).get("status") == "needs_review"


def decision_criteria(state: AgentState) -> list[str]:
    """Return confirmed criteria from the Decision Brief up to the audit limit."""
    return clean_items(
        state.get("brief", {}).get("decision_criteria", []),
        settings.max_brief_items,
        settings.max_brief_item_chars,
    )


def _normalize_criterion(value: Any, criteria: list[str]) -> str:
    """Normalize spelling variants and expose unknown criteria as unclassified."""
    candidate = clean_text(value, settings.max_brief_item_chars)
    if candidate == CROSS_CUTTING_CRITERION:
        return candidate
    return next((item for item in criteria if item.casefold() == candidate.casefold()), UNCLASSIFIED_CRITERION)


def fallback_issue_updates(state: AgentState) -> list[dict[str, Any]]:
    """Derive conservative issue updates from the Challenger if structured output fails."""
    updates: list[dict[str, Any]] = []
    current = {str(item.get("id")): item for item in state.get("issue_ledger", [])}
    for assessment in state.get("challenge", {}).get("issue_assessments", []):
        issue_id = str(assessment.get("issue_id", ""))
        if issue_id not in current:
            continue
        updates.append({
            **current[issue_id],
            "id": issue_id,
            "status": assessment.get("status", "open"),
            "resolution": assessment.get("assessment", ""),
        })

    if current:
        return updates
    candidates = (
        state.get("challenge", {}).get("critical_challenges", [])
        + state.get("challenge", {}).get("missing_evidence", [])
        + state.get("challenge", {}).get("revision_requests", [])
    )
    return [
        {
            "criterion": CROSS_CUTTING_CRITERION,
            "issue": value,
            "decision_impact": "This may affect the validity of the recommendation or the conditions it requires.",
            "priority": "high",
            "status": "open",
            "raised_by": "Challenger",
        }
        for value in candidates[: settings.max_initial_issues]
    ]


def normalize_issue_ledger(updates: list[dict[str, Any]], state: AgentState) -> list[dict[str, Any]]:
    """Merge proposed updates into the issue register and validate references and transitions."""
    previous = [dict(item) for item in state.get("issue_ledger", [])[: settings.max_tracked_issues]]
    by_id = {str(item.get("id")): item for item in previous if item.get("id")}
    by_issue = {str(item.get("issue", "")).strip().casefold(): item for item in previous if item.get("issue")}
    used_ids = set(by_id)
    new_limit = settings.max_initial_issues if not previous else settings.max_new_issues_per_cycle
    new_count = 0
    cycle = state.get("deliberation_cycles", 0) + 1
    valid_options = option_ids(state)
    valid_evidence = evidence_ids(state)
    criteria = decision_criteria(state)

    for raw in updates:
        issue_text = clean_text(raw.get("issue"), settings.max_deliberation_chars)
        requested_id = str(raw.get("id", ""))
        target = by_id.get(requested_id) or by_issue.get(issue_text.casefold())
        if target is None:
            if not issue_text or new_count >= new_limit or len(previous) >= settings.max_tracked_issues:
                continue
            issue_id = next_id("I", used_ids)
            used_ids.add(issue_id)
            target = {"id": issue_id, "created_cycle": cycle}
            previous.append(target)
            by_id[issue_id] = target
            by_issue[issue_text.casefold()] = target
            new_count += 1

        status = str(raw.get("status", target.get("status", "open")))
        status = status if status in ISSUE_STATUSES else "open"
        resolution = clean_text(raw.get("resolution"), settings.max_deliberation_chars)
        # Reopen issues resolved without a rationale so the register cannot imply unsupported progress.
        if status != "open" and not resolution:
            status = "open"
        priority = str(raw.get("priority", target.get("priority", "medium")))
        target.update({
            "criterion": _normalize_criterion(raw.get("criterion", target.get("criterion", "")), criteria),
            "issue": issue_text or target.get("issue", ""),
            "decision_impact": clean_text(raw.get("decision_impact"), settings.max_deliberation_chars)
            or target.get("decision_impact", ""),
            "priority": priority if priority in ISSUE_PRIORITIES else "medium",
            "status": status,
            "raised_by": clean_text(raw.get("raised_by"), 80) or target.get("raised_by", "Facilitator"),
            "affected_option_ids": [value for value in raw.get("affected_option_ids", []) if value in valid_options],
            "resolution": resolution,
            "evidence_ids": [value for value in raw.get("evidence_ids", []) if value in valid_evidence],
            "updated_cycle": cycle,
        })

    return previous
