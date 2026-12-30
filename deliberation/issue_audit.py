"""Normalize audit findings on issue coverage, overlap and clarity."""

from typing import Any

from deliberation.issues import CROSS_CUTTING_CRITERION, UNCLASSIFIED_CRITERION, decision_criteria
from deliberation.state import AgentState
from settings import settings
from utils.output_guard import clean_items, clean_text

AUDIT_STATUSES = {"tracked", "clear", "uncertain"}


def normalize_issue_audit(
    raw_audit: dict[str, Any] | None,
    state: AgentState,
    issue_ledger: list[dict[str, Any]],
) -> dict[str, Any]:
    """Check the Facilitator's semantic audit against the Decision Brief and issue IDs."""
    criteria = decision_criteria(state)
    raw_audit = raw_audit if isinstance(raw_audit, dict) else {}
    raw_coverage = raw_audit.get("criterion_coverage", [])
    by_criterion = {
        clean_text(item.get("criterion"), settings.max_brief_item_chars).casefold(): item
        for item in raw_coverage
        if isinstance(item, dict) and item.get("criterion")
    }
    coverage: list[dict[str, Any]] = []
    valid_issue_ids = {str(issue["id"]) for issue in issue_ledger if issue.get("id")}
    issues_by_id = {str(issue["id"]): issue for issue in issue_ledger if issue.get("id")}
    for criterion in criteria:
        item = by_criterion.get(criterion.casefold())
        direct_ids = [str(issue["id"]) for issue in issue_ledger if issue.get("criterion") == criterion]
        raw_issue_ids = (item or {}).get("issue_ids", [])
        reported_ids = (
            [value for value in raw_issue_ids if value in valid_issue_ids] if isinstance(raw_issue_ids, list) else []
        )
        # Merge Facilitator references with direct assignments because an issue can span criteria.
        linked_ids = list(dict.fromkeys(direct_ids + reported_ids))
        open_ids = [value for value in linked_ids if issues_by_id[value].get("status") == "open"]
        status = str(item.get("status", "uncertain")) if item else "uncertain"
        status = status if status in AUDIT_STATUSES else "uncertain"
        # Marking a criterion clear while issues remain open would contradict the issue register.
        if open_ids:
            status = "tracked"
        elif status == "tracked" and not linked_ids:
            status = "uncertain"
        coverage.append({
            "criterion": criterion,
            "status": status,
            "assessment": clean_text(item.get("assessment"), settings.max_deliberation_chars) if item else "",
            "issue_ids": linked_ids,
        })

    overlap_warnings = clean_items(
        raw_audit.get("overlap_warnings"), settings.max_brief_items, settings.max_brief_item_chars
    )
    generated_warnings: list[str] = []
    unclassified_ids = [str(item["id"]) for item in issue_ledger if item.get("criterion") == UNCLASSIFIED_CRITERION]
    if unclassified_ids:
        generated_warnings.append(f"Issues with no assigned criterion: {', '.join(unclassified_ids)}")
    covered_ids = {issue_id for item in coverage for issue_id in item["issue_ids"]}
    unlinked_cross_cutting = [
        str(item["id"])
        for item in issue_ledger
        if item.get("criterion") == CROSS_CUTTING_CRITERION
        and item.get("status") == "open"
        and item.get("id") not in covered_ids
    ]
    if unlinked_cross_cutting:
        generated_warnings.append(f"Cross-cutting issues with no linked criteria: {', '.join(unlinked_cross_cutting)}")
    reported_clarity = clean_items(
        raw_audit.get("clarity_warnings"), settings.max_brief_items, settings.max_brief_item_chars
    )
    clarity_warnings = clean_items(
        generated_warnings + reported_clarity,
        settings.max_brief_items,
        settings.max_brief_item_chars,
    )

    ready = bool(criteria) and all(item["status"] != "uncertain" for item in coverage)
    ready = ready and not overlap_warnings and not clarity_warnings
    return {
        "status": "ready" if ready else "needs_review",
        "criterion_coverage": coverage,
        "overlap_warnings": overlap_warnings,
        "clarity_warnings": clarity_warnings,
    }
