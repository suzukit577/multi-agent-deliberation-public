"""Score conversation references and Decision Record structure from a saved trace."""

import argparse
import json
from pathlib import Path
from typing import Any


def evaluate_trace(payload: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a trace without side effects and return a score from 0 to 100 with item results."""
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
    """Measure the share of required feedback cited in Strategist response turns."""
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
    """Measure how often reply targets refer to saved turn IDs."""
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
    """Measure the share of referenced IDs found in the matching feedback, research, issue or evidence list."""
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
    """Measure the share of Decision Brief criteria tracked in the issue audit."""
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
    """Measure the share of key decision fields populated in the final record."""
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
    """Return a standard scoring row with reduced floating-point noise."""
    return {"name": name, "score": round(score, 3), "passed": score == 1.0, "details": details}


def main() -> None:
    """Score the specified trace and print JSON for CI or manual review."""
    parser = argparse.ArgumentParser(description="Multi-Agent Deliberation trace quality evaluator")
    parser.add_argument("trace", type=Path, help="A JSON trace from the web interface or CLI")
    args = parser.parse_args()
    payload = json.loads(args.trace.read_text(encoding="utf-8"))
    print(json.dumps(evaluate_trace(payload), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
