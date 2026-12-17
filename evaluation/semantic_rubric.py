"""人手で採点した意味品質scorecardを検証・集計する"""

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
    """人手scorecardの必須metadataと1〜5点の全評価軸を検証する"""
    for field in ("case_id", "reviewer", "model", "profile", "reviewed_at"):
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            raise ValueError(f"{field}は空でない文字列が必要です")

    scores = payload.get("scores")
    if not isinstance(scores, dict):
        raise ValueError("scoresはobjectで指定してください")
    missing = sorted(set(DIMENSIONS) - set(scores))
    unknown = sorted(set(scores) - set(DIMENSIONS))
    if missing or unknown:
        raise ValueError(f"評価軸が一致しません missing={missing}, unknown={unknown}")
    for name, score in scores.items():
        if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
            raise ValueError(f"{name}は1〜5の整数で指定してください")

    notes = payload.get("notes")
    if not isinstance(notes, dict):
        raise ValueError("notesは評価軸ごとのobjectで指定してください")
    if set(notes) != set(DIMENSIONS):
        raise ValueError("notesは全評価軸を過不足なく含めてください")
    if any(not isinstance(value, str) or not value.strip() for value in notes.values()):
        raise ValueError("各評価軸のnotesには根拠を記載してください")

    blockers = payload.get("blocking_failures", [])
    if not isinstance(blockers, list) or any(not isinstance(item, str) for item in blockers):
        raise ValueError("blocking_failuresは文字列配列で指定してください")
    return payload


def summarize_scorecards(scorecards: list[dict[str, Any]]) -> dict[str, Any]:
    """複数reviewerの採点を評価軸別平均と全体平均へ集約する"""
    if not scorecards:
        raise ValueError("1件以上のscorecardが必要です")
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
    """指定したJSON scorecardを検証し、比較可能な集計JSONを標準出力へ返す"""
    parser = argparse.ArgumentParser(description="Human semantic quality scorecard aggregator")
    parser.add_argument("scorecards", type=Path, nargs="+", help="人手評価済みのscorecard JSON")
    args = parser.parse_args()
    payloads = [json.loads(path.read_text(encoding="utf-8")) for path in args.scorecards]
    print(json.dumps(summarize_scorecards(payloads), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
