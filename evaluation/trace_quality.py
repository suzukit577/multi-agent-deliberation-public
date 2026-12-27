"""保存済みtraceから会話参照とDecision Recordの構造品質を採点する"""

import argparse
import json
from pathlib import Path
from typing import Any


def evaluate_trace(payload: dict[str, Any]) -> dict[str, Any]:
    """trace payloadを副作用なく評価し、0〜100点と項目別結果を返す"""
    state = payload.get("state", payload)
    turns = state.get("deliberation_turns", [])
    feedback = state.get("feedback_items", [])
    issues = state.get("issue_ledger", [])
    evidence = state.get("evidence", [])
    research = state.get("research_backlog", [])
    checks = [
        _feedback_coverage(feedback, turns),
        _reply_integrity(turns),
        _reference_integrity(turns, feedback, issues, evidence, research),
        _criteria_coverage(state),
        _record_completeness(state.get("final_report", {})),
    ]
    overall = round(sum(item["score"] for item in checks) / len(checks) * 100)
    return {"score": overall, "checks": checks}


def _feedback_coverage(feedback: list[dict], turns: list[dict]) -> dict[str, Any]:
    """修正必須FeedbackがStrategistのresponse turnから参照された割合を測る"""
    required = {
        str(item.get("id"))
        for item in feedback
        if item.get("requires_revision") is True and item.get("severity") in {"high", "medium"}
    }
    answered = {str(item) for turn in turns if turn.get("kind") == "response" for item in turn.get("feedback_ids", [])}
    missing = sorted(required - answered)
    score = len(required & answered) / len(required) if required else 1.0
    return _check("feedback_coverage", score, {"required": sorted(required), "missing": missing})


def _reply_integrity(turns: list[dict]) -> dict[str, Any]:
    """全reply先が保存された発言IDとして存在する割合を測る"""
    turn_ids = {str(item.get("id")) for item in turns}
    references = [str(parent) for turn in turns for parent in turn.get("reply_to_ids", [])]
    invalid = [item for item in references if item not in turn_ids]
    score = (len(references) - len(invalid)) / len(references) if references else 1.0
    return _check("reply_integrity", score, {"invalid": invalid})


def _reference_integrity(
    turns: list[dict],
    feedback: list[dict],
    issues: list[dict],
    evidence: list[dict],
    research: list[dict],
) -> dict[str, Any]:
    """発言が参照する ID のうち、対応するフィードバック、調査依頼、論点、根拠の一覧にある割合を測る"""
    valid = {
        "feedback_ids": {str(item.get("id")) for item in feedback},
        "research_request_ids": {str(item.get("id")) for item in research},
        "issue_ids": {str(item.get("id")) for item in issues},
        "evidence_ids": {str(item.get("id")) for item in evidence},
    }
    total = 0
    invalid: list[str] = []
    for turn in turns:
        for field, known in valid.items():
            for value in turn.get(field, []):
                total += 1
                if str(value) not in known:
                    invalid.append(f"{turn.get('id')}:{value}")
    score = (total - len(invalid)) / total if total else 1.0
    return _check("reference_integrity", score, {"invalid": invalid})


def _criteria_coverage(state: dict[str, Any]) -> dict[str, Any]:
    """Decision Briefの判断基準が論点監査で追跡されている割合を測る"""
    criteria = {str(item) for item in state.get("brief", {}).get("decision_criteria", [])}
    coverage = state.get("issue_audit", {}).get("criterion_coverage", [])
    covered = {
        str(item.get("criterion"))
        for item in coverage
        if item.get("criterion") and item.get("status") in {"tracked", "clear"}
    }
    missing = sorted(criteria - covered)
    uncertain = sorted(
        str(item.get("criterion")) for item in coverage if item.get("criterion") and item.get("status") == "uncertain"
    )
    score = len(criteria & covered) / len(criteria) if criteria else 1.0
    return _check("criteria_coverage", score, {"missing": missing, "uncertain": uncertain})


def _record_completeness(record: dict[str, Any]) -> dict[str, Any]:
    """Decision Recordの主要判断要素が空でない割合を測る"""
    required = (
        "recommendation",
        "rationale",
        "recommended_option_id",
        "criteria_assessment",
        "options_considered",
        "action_items",
    )
    missing = [field for field in required if not record.get(field)]
    return _check("record_completeness", (len(required) - len(missing)) / len(required), {"missing": missing})


def _check(name: str, score: float, details: dict[str, Any]) -> dict[str, Any]:
    """浮動小数の揺れを抑えた共通評価行を返す"""
    return {"name": name, "score": round(score, 3), "passed": score == 1.0, "details": details}


def main() -> None:
    """指定traceを評価し、CIや目視確認で扱えるJSONを標準出力へ返す"""
    parser = argparse.ArgumentParser(description="Multi-Agent Deliberation trace quality evaluator")
    parser.add_argument("trace", type=Path, help="A JSON trace from the web interface or CLI")
    args = parser.parse_args()
    payload = json.loads(args.trace.read_text(encoding="utf-8"))
    print(json.dumps(evaluate_trace(payload), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
