"""固定入力の18試行を順に実行し、生成履歴と採点資料を別々にローカル保存する"""

import argparse
import json
import math
import os
import random
import shutil
import subprocess  # nosec B404 版と変更の有無の確認だけに使う
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic
from uuid import uuid4

from evaluation.fixed_inputs import BASE, FOCUSED, MODEL, PANEL, SINGLE, digest, fixed_text, load_cases, schedule
from evaluation.fixed_provider import CALLS, SECONDS, TOKENS, Meter
from evaluation.fixed_workflow import deliberate, initial, inspect_record, single
from settings import settings

ROOT = BASE.parent


def save(path: Path, payload: dict) -> None:
    """以前の試行と混ざらないよう、既存の結果があれば停止する"""
    with path.open("x", encoding="utf-8") as out:
        json.dump(payload, out, ensure_ascii=False, indent=2)


def revision() -> str:
    """試行間でコードを混ぜないよう、未記録の変更があるときは実行しない"""
    # 作業ディレクトリ内の同名ファイルや利用者の入力を実行しない
    git = shutil.which("git", path=os.defpath)
    if not git or not Path(git).is_absolute():
        raise ValueError("Git is required on the system search path")
    if subprocess.check_output([git, "status", "--porcelain"], cwd=ROOT, shell=False):  # nosec B603 固定引数のみ
        raise ValueError("A clean checkout is required")
    sha = subprocess.check_output([git, "rev-parse", "HEAD"], cwd=ROOT, shell=False)  # nosec B603 固定引数のみ
    return sha.decode("ascii").strip()


def manifest(
    cases: list[dict], profile: str = "standard", max_usd: float | None = None, *, verbosity: str = "medium"
) -> dict:
    """API利用前に実行版、条件、提示順、採点者別の対応表を固定する"""
    if verbosity not in {"medium", "low"} or (verbosity == "low" and profile != "focused"):
        raise ValueError("Low verbosity is defined only for the focused comparison")
    paths = [
        *sorted((ROOT / "prompts").glob("*.txt")),
        *sorted((BASE / "inputs").glob("*.txt")),
        BASE / "baseline-protocol.md",
        BASE / "README.md",
        BASE / "baseline-materials.json",
        BASE / "cases.json",
        ROOT / "uv.lock",
        ROOT / "settings.py",
        *sorted(BASE.glob("fixed_*.py")),
        Path(__file__).resolve(),
    ]
    trials = []
    for case, repeat, mode in schedule(cases, profile):
        key = uuid4().hex
        trials.append(
            dict(
                case_id=case["case_id"],
                repeat=repeat,
                method=mode,
                artifact_id=key,
                trace=f"audit/{key}.json",
                packet=f"review/{key}.json",
                scorecards={r: f"scores/{r}/{key}.json" for r in ("r1", "r2")},
                effort={r: f"effort/{r}/{key}.json" for r in ("r1", "r2")},
            )
        )
    order = [t["artifact_id"] for t in trials]
    random.SystemRandom().shuffle(order)
    return dict(
        commit=revision(),
        dirty=False,
        diff_sha256=digest(b""),
        started=datetime.now(UTC).isoformat(),
        files={str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in paths},
        model=MODEL,
        reasoning="low",
        verbosity=verbosity,
        max_retries=0,
        web_search=False,
        profile=profile,
        max_usd=max_usd,
        max_calls=CALLS,
        max_tokens=TOKENS,
        max_seconds=SECONDS,
        output_caps={k: v for k, v in settings.model_dump().items() if k.endswith("max_output_tokens")},
        pricing_usd_per_million={"date": "2026-12-28", "input": 2, "cached": 0.1, "output": 10},
        trials=trials,
        review_order=order,
    )


def execute(case: dict, trial: dict, root: Path, *, verbosity: str = "medium") -> dict:
    """失敗も分母に残す。例外本文や生成結果は公開用の集計へ含めない"""
    meter = Meter(fixed_text(case), verbosity=verbosity)
    if trial["method"] not in (SINGLE, PANEL, FOCUSED):
        raise ValueError("Unknown comparison method")
    state = initial(case, "focused" if trial["method"] == FOCUSED else "standard")
    panel = trial["method"] != SINGLE
    error = None
    try:
        state = deliberate(state, meter) if panel else single(state, meter)
    except Exception as exc:
        error = type(exc).__name__
        meter.flags.add("stopped")
    elapsed = monotonic() - meter.started
    if elapsed >= SECONDS:
        meter.flags.add("budget_exceeded")
    checks = inspect_record(state, meter.raw_record, case, panel)
    if not all(checks["common"].values()) or not all(checks["trace"].values()):
        meter.flags.add("structure")
    record = state["final_report"]
    if record:
        # 方式名や運用メトリクスを除き、原文と判断に必要な欄だけを評価者へ渡す
        supplied = {
            k: v
            for k, v in record.items()
            if k
            not in {"open_issue_ids", "unresolved_research_request_ids", "missing_review_perspective_ids", "warnings"}
        }
        save(
            root / trial["packet"],
            dict(
                artifact_id=trial["artifact_id"],
                case_id=case["case_id"],
                input=case["original"],
                sources=case["sources"],
                criteria=case["decision_criteria"],
                options=[{k: o[k] for k in ("id", "name", "summary")} for o in state["options"]],
                record=supplied,
            ),
        )
    else:
        meter.flags.add("no_record")
    result = dict(
        **trial,
        verbosity=verbosity,
        elapsed_seconds=elapsed,
        usage_tokens=meter.tokens if "usage_unknown" not in meter.flags else None,
        tool_calls=0,
        calls=meter.calls,
        estimated_usd=meter.cost(),
        flags=sorted(meter.flags),
        error=error,
        checks=checks,
        cycles=state["deliberation_cycles"],
        record_available=bool(record),
        excess_tokens=max(0, meter.tokens - TOKENS),
    )
    save(root / trial["trace"], dict(state=state, raw_record=meter.raw_record, result=result))
    return result


def check_trial_budget(plan: dict, spent: float) -> None:
    """次の試行の全枠を出力単価で見積もり、残額が不足すれば送信前に止める"""
    target = plan["max_usd"]
    if target is None:
        return
    estimate = plan["max_tokens"] * plan["pricing_usd_per_million"]["output"] / 1_000_000
    if not math.isfinite(target) or target <= 0 or spent + estimate > target:
        raise SystemExit("Comparison stopped before the next trial: insufficient estimated budget")


def main() -> None:
    """標準出力は進捗のみとし、明示されたときだけ課金を伴う比較を開始する"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument(
        "--focused", action="store_true", help="Compare one round with two reviewers against single pass"
    )
    parser.add_argument("--max-usd", type=float, help="Estimated spend target for this batch, in USD")
    parser.add_argument("--verbosity", choices=("medium", "low"), default="medium")
    args = parser.parse_args()
    if args.verbosity == "low" and not args.focused:
        parser.error("--verbosity low requires --focused")
    if args.focused and args.live and args.max_usd is None:
        parser.error("--focused --live requires --max-usd")
    if args.max_usd is not None and (not math.isfinite(args.max_usd) or args.max_usd <= 0):
        parser.error("--max-usd must be finite and positive")
    cases = load_cases()
    plan = manifest(cases, "focused" if args.focused else "standard", args.max_usd, verbosity=args.verbosity)
    if not args.live:
        print(
            "Verified",
            plan["profile"],
            plan["verbosity"],
            len(cases),
            "cases and",
            len(plan["trials"]),
            "planned trials",
        )
        return
    root = ROOT / "tmp" / ("baseline-" + uuid4().hex)
    for sub in ("audit", "review", "scores/r1", "scores/r2", "effort/r1", "effort/r2"):
        (root / sub).mkdir(parents=True, exist_ok=False)
    save(root / "manifest.json", plan)
    save(root / "review/order.json", {"order": plan["review_order"]})
    print(root.name, flush=True)
    by_id = {c["case_id"]: c for c in cases}
    spent = 0.0
    with (root / "results.jsonl").open("x") as out:
        for n, trial in enumerate(plan["trials"], 1):
            check_trial_budget(plan, spent)
            if revision() != plan["commit"]:
                raise ValueError("Revision changed")
            row = execute(by_id[trial["case_id"]], trial, root, verbosity=plan["verbosity"])
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            print(
                n,
                row["method"],
                len(row["calls"]),
                row["flags"],
                row["error"],
                round(row["elapsed_seconds"], 1),
                flush=True,
            )
            if "settings_rejected" in row["flags"] or "usage_unknown" in row["flags"] or row["error"]:
                raise SystemExit("Comparison stopped before the next trial")
            if args.max_usd is not None:
                if row["estimated_usd"] is None:
                    raise SystemExit("Comparison stopped: cost unknown")
                spent += row["estimated_usd"]
                print(f"Estimated batch cost: USD {spent:.4f}", flush=True)


if __name__ == "__main__":
    main()
