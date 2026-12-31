"""Summarize one fixed-source comparison without generated text or reviewer information."""

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

from evaluation.fixed_inputs import MODEL, PANELS, SINGLE, digest, fixed_text, load_cases, schedule

FLAGS = {
    "stopped",
    "structure",
    "provider_failure",
    "settings_rejected",
    "budget_exceeded",
    "editor_reserve",
    "usage_unknown",
    "incomplete",
    "fallback",
    "no_record",
    "insufficient_quota",
    "rate_limited",
}


def usage(row: dict, source_hash: str) -> dict:
    """Check source and usage consistency and leave totals unknown for trials with missing responses."""
    inputs_total = outputs_total = 0
    cached_total: int | None = 0
    reported = 0
    for call in row["calls"]:
        if call["source_sha256"] != source_hash or not re.fullmatch("[0-9a-f]{64}", call["prompt_sha256"]):
            raise ValueError("Inconsistent source or prompt digest")
        if "input" not in call and "output" not in call:
            continue
        inputs, outputs, cached = call.get("input"), call.get("output"), call.get("cached")
        if type(inputs) is not int or inputs <= 0 or type(outputs) is not int or outputs < 0:
            raise ValueError("Invalid usage")
        reported += 1
        inputs_total += inputs
        outputs_total += outputs
        # Input and output totals remain usable without cache details.
        if cached is None:
            cached_total = None
        elif type(cached) is not int or not 0 <= cached <= inputs:
            raise ValueError("Invalid cached input")
        elif cached_total is not None:
            cached_total += cached

    missing = reported != len(row["calls"])
    expected = None if missing else inputs_total + outputs_total
    if missing != ("usage_unknown" in row["flags"]) or row["usage_tokens"] != expected:
        raise ValueError("Inconsistent usage total")
    cost = row["estimated_usd"]
    if cost is not None and (missing or cached_total is None or not math.isfinite(cost) or cost < 0):
        raise ValueError("Inconsistent cost estimate")
    return dict(
        calls=len(row["calls"]),
        reported_calls=reported,
        matching_model_names=sum(call.get("model") == MODEL for call in row["calls"]),
        reported={"input": inputs_total, "cached": cached_total, "output": outputs_total},
        total_tokens=expected,
        estimated_usd=cost,
    )


def summarize(plan: dict, rows: list[dict]) -> dict:
    """Match trials from the start of the plan and count each method's trials including unstarted runs."""
    profile = plan.get("profile", "standard")
    if profile not in PANELS:
        raise ValueError("Unknown comparison profile")
    # Earlier records omitted this field because the comparison command fixed effort at medium.
    verbosity = plan.get("verbosity", "medium")
    if verbosity not in {"medium", "low"} or (verbosity == "low" and profile != "focused"):
        raise ValueError("Unexpected verbosity")
    expected = schedule(load_cases(), profile)
    trials = plan["trials"]
    if (
        len(trials) != len(expected)
        or len(rows) > len(trials)
        or len({t["artifact_id"] for t in trials}) != len(trials)
        or not re.fullmatch("[0-9a-f]{40}", plan["commit"])
        or plan["model"] != MODEL
    ):
        raise ValueError("Invalid comparison manifest")

    counts = {method: Counter() for method in (SINGLE, PANELS[profile])}
    results = []
    for i, (case, repeat, method) in enumerate(expected):
        trial = trials[i]
        if (trial["case_id"], trial["repeat"], trial["method"]) != (case["case_id"], repeat, method):
            raise ValueError("Unexpected trial order")
        if i >= len(rows):
            counts[method]["unattempted"] += 1
            continue
        row = rows[i]
        if row.get("verbosity", "medium") != verbosity:
            raise ValueError("Trial verbosity differs from the plan")
        if any(row[key] != trial[key] for key in ("artifact_id", "case_id", "method", "repeat")):
            raise ValueError("Trial does not match the plan")
        flags = set(row["flags"])
        if flags - FLAGS or row["tool_calls"] != 0 or ("no_record" in flags) != (not row["record_available"]):
            raise ValueError("Inconsistent trial outcome")
        # Reviewers can score a readable record as incomplete even after generation fails.
        status = "complete" if not flags else ("incomplete" if row["record_available"] else "unscorable")
        counts[method][status] += 1
        seconds = row["elapsed_seconds"]
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError("Invalid elapsed time")
        results.append(
            dict(
                case_id=case["case_id"],
                repeat=repeat,
                method=method,
                status=status,
                flags=sorted(flags),
                elapsed_seconds=round(seconds, 3),
                tool_calls=0,
                **usage(row, digest(fixed_text(case).encode())),
            )
        )
    return dict(
        commit=plan["commit"],
        profile=profile,
        verbosity=verbosity,
        planned=len(trials),
        attempted=len(rows),
        counts=counts,
        results=results,
    )


def paired_resources(summary: dict) -> dict:
    """Pair validated attempts by case and repeat, retaining failures and unknown usage."""
    panel = PANELS[summary["profile"]]
    groups: dict[tuple[str, int], dict[str, dict]] = {}
    for result in summary["results"]:
        key = (result["case_id"], result["repeat"])
        group = groups.setdefault(key, {})
        method = result["method"]
        if method not in (SINGLE, panel) or method in group:
            raise ValueError("Expected at most one attempt per method and pair")
        group[method] = result

    pairs = []
    for (case, repeat), group in groups.items():
        if len(group) != 2:
            continue
        single, multiple = group[SINGLE], group[panel]
        differences = {}
        for field in ("total_tokens", "elapsed_seconds", "estimated_usd"):
            a, b = single[field], multiple[field]
            differences[field] = None if a is None or b is None else b - a
        pairs.append({
            "case_id": case,
            "repeat": repeat,
            "single_status": single["status"],
            "panel_status": multiple["status"],
            "panel_minus_single": differences,
        })
    return {
        "panel": panel,
        "verbosity": summary["verbosity"],
        "planned_pairs": summary["planned"] // 2,
        "matched_pairs": len(pairs),
        "unpaired_attempts": len(groups) - len(pairs),
        "pairs": pairs,
    }


def main() -> None:
    """Read the plan and records from a run directory and print only aggregates."""
    parser = argparse.ArgumentParser()
    parser.add_argument("batch", type=Path)
    parser.add_argument("--paired", action="store_true", help="Report panel minus single for each matched attempt")
    args = parser.parse_args()
    root = args.batch
    plan = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in (root / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    summary = summarize(plan, rows)
    print(json.dumps(paired_resources(summary) if args.paired else summary, indent=2))


if __name__ == "__main__":
    main()
