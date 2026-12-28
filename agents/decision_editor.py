"""熟議stateを監査可能なDecision Recordへ編集するDecision Editor"""

import logging

from pydantic import BaseModel, Field

from agents.common import invoke_structured
from deliberation.context import (
    evidence_ids,
    feedback_context,
    human_directives_prompt_context,
    option_ids,
    prompt_json,
    research_backlog_context,
    reviews_context,
)
from deliberation.state import AgentState
from llm.provider_errors import raise_for_fatal_provider_error
from settings import settings
from utils.llm_metrics import failed_metrics
from utils.output_guard import clean_items, clean_text
from utils.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


class CriterionAssessment(BaseModel):
    """単一判断基準に対する最終評価"""

    criterion: str
    assessment: str


class OptionDisposition(BaseModel):
    """比較した選択肢の採否と理由"""

    option_id: str
    disposition: str
    reason: str


class ActionItem(BaseModel):
    """Decision Recordに残す担当と時期を伴う次アクション"""

    action: str
    owner: str
    timing: str


class DecisionRecordOutput(BaseModel):
    """Decision Editorが返す最終成果物schema"""

    title: str
    recommendation: str
    executive_summary: str
    rationale: str
    recommended_option_id: str = ""
    criteria_assessment: list[CriterionAssessment] = Field(default_factory=list)
    options_considered: list[OptionDisposition] = Field(default_factory=list)
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    dissenting_views: list[str] = Field(default_factory=list)
    assumptions_and_risks: list[str] = Field(default_factory=list)
    remaining_questions: list[str] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(default_factory=list)


def build_decision_editor_input_prompt(state: AgentState) -> dict[str, str]:
    """UI表示とLLM呼び出しで共有するDecision Editor入力を返す"""
    return {
        "system": load_prompt("decision_editor_system"),
        "user": load_prompt("decision_editor_user").format(
            brief=prompt_json(state["brief"]),
            evidence=prompt_json(state["evidence"]),
            allowed_evidence_ids=prompt_json(sorted(evidence_ids(state))),
            research_backlog=research_backlog_context(state),
            options=prompt_json(state["options"]),
            evaluations=reviews_context(state),
            challenge=prompt_json(feedback_context(state["challenge"])),
            issue_ledger=prompt_json(state["issue_ledger"]),
            synthesis=prompt_json(state["synthesis"]),
            feedback=human_directives_prompt_context(state),
        ),
    }


def _fallback_record(state: AgentState) -> dict:
    """最終生成失敗時も推奨・異論・残課題を失わないDecision Recordを返す"""
    synthesis = state["synthesis"]
    open_issues = [item for item in state["issue_ledger"] if item.get("status") == "open"]
    accepted_risks = [item.get("issue", "") for item in state["issue_ledger"] if item.get("status") == "accepted_risk"]
    return {
        "title": clean_text(state["brief"].get("decision_statement"), 160),
        "recommendation": clean_text(synthesis.get("recommendation"), settings.max_record_item_chars),
        "executive_summary": clean_text(synthesis.get("rationale"), settings.max_record_item_chars),
        "rationale": clean_text(synthesis.get("rationale"), settings.max_record_item_chars),
        "recommended_option_id": synthesis.get("recommendation_id", ""),
        "criteria_assessment": [],
        "options_considered": [
            {"option_id": item["id"], "disposition": "Considered", "reason": item.get("summary", "")}
            for item in state["options"]
        ],
        "supporting_evidence_ids": synthesis.get("evidence_ids", []),
        "dissenting_views": state["challenge"].get("critical_challenges", []),
        "assumptions_and_risks": state["challenge"].get("unverified_assumptions", [])
        + state["challenge"].get("failure_scenarios", [])
        + accepted_risks,
        "remaining_questions": _remaining_questions(synthesis.get("open_questions", []), state),
        "open_issue_ids": [str(item.get("id", "")) for item in open_issues if item.get("id")],
        "unresolved_research_request_ids": _unresolved_research_request_ids(state),
        "warnings": list(state["research_warnings"]),
        "missing_review_perspective_ids": _missing_review_perspective_ids(state),
        "action_items": [],
    }


def _normalize_record(parsed: DecisionRecordOutput, state: AgentState) -> dict:
    """最終成果物の参照ID、件数、文字数をstate契約へ揃える"""
    valid_options = option_ids(state)
    valid_evidence = evidence_ids(state)
    recommended = parsed.recommended_option_id
    if recommended not in valid_options:
        recommended = str(state["synthesis"].get("recommendation_id", ""))
    open_issues = [item for item in state["issue_ledger"] if item.get("status") == "open"]
    accepted_risks = [item.get("issue", "") for item in state["issue_ledger"] if item.get("status") == "accepted_risk"]
    return {
        "title": clean_text(parsed.title, 160),
        "recommendation": clean_text(parsed.recommendation, settings.max_record_item_chars),
        "executive_summary": clean_text(parsed.executive_summary, settings.max_record_item_chars),
        "rationale": clean_text(parsed.rationale, settings.max_record_item_chars),
        "recommended_option_id": recommended,
        "criteria_assessment": [
            {
                "criterion": clean_text(item.criterion, 120),
                "assessment": clean_text(item.assessment, settings.max_record_item_chars),
            }
            for item in parsed.criteria_assessment[: settings.max_record_items]
        ],
        "options_considered": [
            {
                "option_id": item.option_id,
                "disposition": clean_text(item.disposition, 100),
                "reason": clean_text(item.reason, settings.max_record_item_chars),
            }
            for item in parsed.options_considered[: settings.max_options]
            if item.option_id in valid_options
        ],
        "supporting_evidence_ids": [item for item in parsed.supporting_evidence_ids if item in valid_evidence],
        "dissenting_views": clean_items(
            parsed.dissenting_views, settings.max_record_items, settings.max_record_item_chars
        ),
        "assumptions_and_risks": clean_items(
            parsed.assumptions_and_risks + accepted_risks,
            settings.max_record_items,
            settings.max_record_item_chars,
        ),
        "remaining_questions": _remaining_questions(parsed.remaining_questions, state),
        "open_issue_ids": [str(item.get("id", "")) for item in open_issues if item.get("id")],
        "unresolved_research_request_ids": _unresolved_research_request_ids(state),
        "warnings": list(state["research_warnings"]),
        "missing_review_perspective_ids": _missing_review_perspective_ids(state),
        "action_items": [
            {
                "action": clean_text(item.action, settings.max_record_item_chars),
                "owner": clean_text(item.owner, 120),
                "timing": clean_text(item.timing, 120),
            }
            for item in parsed.action_items[: settings.max_record_items]
        ],
    }


def _research_gaps(state: AgentState) -> list[str]:
    """引用で回答できなかった調査要求を最終記録の残課題として返す"""
    return [
        clean_text(item.get("question"), settings.max_record_item_chars)
        for item in state.get("research_backlog", [])
        if item.get("status") in {"pending", "unresolved"} and item.get("question")
    ]


def _unresolved_research_request_ids(state: AgentState) -> list[str]:
    """未完了の調査要求IDを自然言語の表示上限とは別に返す"""
    return [
        str(item.get("id", ""))
        for item in state.get("research_backlog", [])
        if item.get("status") in {"pending", "unresolved"} and item.get("id")
    ]


def _missing_review_perspective_ids(state: AgentState) -> list[str]:
    """正常に取得できなかった専門レビュー視点IDを返す"""
    return [
        str(item.get("perspective_id", ""))
        for item in state.get("evaluations", [])
        if item.get("status") != "ok" and item.get("perspective_id")
    ]


def _remaining_questions(generated: list[str], state: AgentState) -> list[str]:
    """決定論的な残課題を優先し、生成項目を残り枠へ追加する"""
    open_issues = [item.get("issue", "") for item in state["issue_ledger"] if item.get("status") == "open"]
    required = open_issues + _research_gaps(state) + state["research_warnings"]
    return clean_items(
        required + generated,
        settings.max_record_items,
        settings.max_record_item_chars,
    )


def run_decision_editor(llm, state: AgentState) -> tuple[dict, dict]:
    """Decision RecordとLLMメトリクスを返す"""
    prompt = build_decision_editor_input_prompt(state)
    try:
        parsed, metrics = invoke_structured(llm, DecisionRecordOutput, prompt["system"], prompt["user"])
        return _normalize_record(parsed, state) if parsed else _fallback_record(state), metrics
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        logger.warning("Decision Editor output failed: %s", exc)
        return _fallback_record(state), failed_metrics()
