"""論点台帳のID、状態遷移、件数上限を決定論的に管理する"""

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
    """stateに登録済みの論点IDだけを返す"""
    return {str(item.get("id")) for item in state.get("issue_ledger", []) if item.get("id")}


def has_blocking_issues(state: AgentState) -> bool:
    """自動再検討の対象となる高優先度の未解決論点があるか返す"""
    return any(
        item.get("status") == "open" and item.get("priority") == "high" for item in state.get("issue_ledger", [])
    )


def issue_audit_needs_review(state: AgentState) -> bool:
    """論点設計の監査に抜け、重複、曖昧さが残っているか返す"""
    return state.get("issue_audit", {}).get("status") == "needs_review"


def decision_criteria(state: AgentState) -> list[str]:
    """Decision Briefに確定した判断基準を監査用の上限内で返す"""
    return clean_items(
        state.get("brief", {}).get("decision_criteria", []),
        settings.max_brief_items,
        settings.max_brief_item_chars,
    )


def _normalize_criterion(value: Any, criteria: list[str]) -> str:
    """表記揺れを吸収し、未知の判断基準を未分類として可視化する"""
    candidate = clean_text(value, settings.max_brief_item_chars)
    if candidate == CROSS_CUTTING_CRITERION:
        return candidate
    return next((item for item in criteria if item.casefold() == candidate.casefold()), UNCLASSIFIED_CRITERION)


def fallback_issue_updates(state: AgentState) -> list[dict[str, Any]]:
    """構造化出力失敗時にChallenger出力から保守的な論点更新を作る"""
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
    """LLMの論点更新を既存台帳へ統合し、参照と状態遷移を検証する"""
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
        # 解決理由のない状態変更は、見かけ上の論点消化になるため未解決へ戻す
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
