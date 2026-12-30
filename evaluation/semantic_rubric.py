"""Validate and summarize human scorecards for semantic quality."""

import argparse
import json
from pathlib import Path
from statistics import fmean
from typing import Any

DIMENSIONS = (
    "framing_clarity",
    "issue_mece",
    "evidence_quality",
    "option_distinctness",
    "counterargument_strength",
    "recommendation_traceability",
    "actionability",
    "uncertainty_calibration",
)


def validate_scorecard(payload: dict[str, Any]) -> dict[str, Any]:
    """Check required metadata and every rating on the 1–5 scale."""
    for field in ("case_id", "reviewer", "model", "profile", "reviewed_at"):
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            raise ValueError(f"{field} must be a nonempty string.")

    scores = payload.get("scores")
    if not isinstance(scores, dict):
        raise ValueError("Provide scores as a JSON object.")
    missing = sorted(set(DIMENSIONS) - set(scores))
    unknown = sorted(set(scores) - set(DIMENSIONS))
    if missing or unknown:
        raise ValueError(f"Scorecard dimensions do not match. Missing={missing}, unknown={unknown}")
    for name, score in scores.items():
        if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
            raise ValueError(f"{name} must be an integer from 1 to 5.")

    notes = payload.get("notes")
    if not isinstance(notes, dict):
        raise ValueError("Provide notes as a JSON object keyed by dimension.")
    if set(notes) != set(DIMENSIONS):
        raise ValueError("The keys in notes must match the full set of dimensions.")
    if any(not isinstance(value, str) or not value.strip() for value in notes.values()):
        raise ValueError("Explain the basis for each score in notes.")

    blockers = payload.get("blocking_failures", [])
    if not isinstance(blockers, list) or any(not isinstance(item, str) for item in blockers):
        raise ValueError("Provide blocking_failures as an array of strings.")
    return payload


def summarize_scorecards(scorecards: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate reviewer scores by dimension and overall."""
    if not scorecards:
        raise ValueError("Provide at least one scorecard.")
    validated = [validate_scorecard(item) for item in scorecards]
    cases = sorted({item["case_id"] for item in validated})
    by_dimension = {name: round(fmean(item["scores"][name] for item in validated), 2) for name in DIMENSIONS}
    return {
        "scorecard_count": len(validated),
        "case_ids": cases,
        "overall_average": round(fmean(by_dimension.values()), 2),
        "by_dimension": by_dimension,
        "blocking_failures": sorted({failure for item in validated for failure in item.get("blocking_failures", [])}),
    }


def main() -> None:
    """Validate a JSON scorecard and write comparable aggregate JSON to stdout."""
    parser = argparse.ArgumentParser(description="Human semantic quality scorecard aggregator")
    parser.add_argument("scorecards", type=Path, nargs="+", help="JSON scorecards completed by human reviewers")
    args = parser.parse_args()
    payloads = [json.loads(path.read_text(encoding="utf-8")) for path in args.scorecards]
    print(json.dumps(summarize_scorecards(payloads), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
