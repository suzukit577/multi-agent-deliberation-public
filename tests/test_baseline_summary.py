"""Include unattempted trials and unknown usage in summaries of interrupted runs."""

import json
from copy import deepcopy
from unittest import TestCase

from evaluation.fixed_inputs import MODEL, PANEL, SINGLE, digest, fixed_text, load_cases, schedule
from evaluation.summarize_baseline import paired_resources, summarize


class SummaryTest(TestCase):
    """Check reconciliation errors and aggregation units with fictional records."""

    def setUp(self):
        """Create the full ordered plan and the first single-pass and deliberation trials."""
        cases = load_cases()
        trials = [
            dict(case_id=case["case_id"], repeat=repeat, method=method, artifact_id=f"private-{i}")
            for i, (case, repeat, method) in enumerate(schedule(cases))
        ]
        self.plan: dict = dict(commit="1" * 40, model=MODEL, trials=trials)
        call = dict(
            input=10,
            cached=2,
            output=5,
            model=MODEL,
            prompt_sha256="a" * 64,
            source_sha256=digest(fixed_text(cases[0]).encode()),
        )
        self.rows: list[dict] = [
            dict(
                **trial,
                calls=[call.copy()],
                tool_calls=0,
                flags=[],
                record_available=True,
                usage_tokens=15,
                estimated_usd=0.0000662,
                elapsed_seconds=1.25,
                trace="hidden",
            )
            for trial in trials[:2]
        ]

    def test_missing_usage_keeps_reported_subtotals_and_original_denominator(self):
        """Keep missing usage unknown and distinguish unattempted trials from unscorable results."""
        row = self.rows[1]
        first = row["calls"][0]
        row["calls"].append(dict(source_sha256=first["source_sha256"], prompt_sha256="b" * 64))
        row.update(usage_tokens=None, estimated_usd=None, record_available=False, flags=["usage_unknown", "no_record"])
        data = summarize(self.plan, self.rows)
        self.assertEqual(data["planned"], 18)
        self.assertEqual(data["attempted"], 2)
        self.assertEqual(data["counts"][SINGLE], {"complete": 1, "unattempted": 8})
        self.assertEqual(data["counts"][PANEL], {"unscorable": 1, "unattempted": 8})
        panel = data["results"][1]
        self.assertEqual(panel["reported"], {"input": 10, "output": 5, "cached": 2})
        self.assertEqual((panel["reported_calls"], panel["calls"]), (1, 2))
        self.assertIsNone(panel["total_tokens"])
        self.assertIsNone(panel["estimated_usd"])
        self.assertNotIn("private-", json.dumps(data))
        self.assertNotIn("hidden", json.dumps(data))

    def test_readable_fallback_is_incomplete(self):
        """Exclude fallback trials from completed counts even when they have a record."""
        self.rows[1]["flags"] = ["fallback"]
        self.assertEqual(summarize(self.plan, self.rows)["results"][1]["status"], "incomplete")

    def test_mismatches_are_not_aggregated(self):
        """Reject inconsistencies in order, mappings, sources and usage."""
        for rows in (self.rows[::-1], self.rows * 2, [self.rows[1]]):
            with self.assertRaises(ValueError):
                summarize(self.plan, rows)
        for change in (dict(source_sha256="0" * 64), dict(cached=11), dict(input=6), dict(output=-1)):
            rows = deepcopy(self.rows)
            rows[0]["calls"][0].update(change)
            with self.assertRaises(ValueError):
                summarize(self.plan, rows)
        self.plan["trials"][-1]["artifact_id"] = "private-0"
        with self.assertRaises(ValueError):
            summarize(self.plan, self.rows)

    def test_pair_costs_include_incomplete_trials_and_preserve_direction(self):
        """Report the panel increment even when the panel ran first or returned a fallback."""
        self.rows[1].update(flags=["fallback"], elapsed_seconds=1.0, estimated_usd=None)
        self.rows[1]["calls"][0]["output"] += 3
        self.rows[1]["usage_tokens"] += 3
        report = summarize(self.plan, self.rows)
        report["results"].reverse()
        paired = paired_resources(report)
        self.assertEqual((paired["planned_pairs"], paired["matched_pairs"]), (9, 1))
        pair = paired["pairs"][0]
        self.assertEqual(pair["panel_status"], "incomplete")
        self.assertEqual(
            pair["panel_minus_single"], {"total_tokens": 3, "elapsed_seconds": -0.25, "estimated_usd": None}
        )
        report["results"].append(report["results"][0])
        with self.assertRaises(ValueError):
            paired_resources(report)

    def test_no_pair_until_both_attempts_exist(self):
        """An interrupted pair and an unknown token total must not become zero differences."""
        partial = paired_resources(summarize(self.plan, self.rows[:1]))
        self.assertEqual((partial["matched_pairs"], partial["unpaired_attempts"]), (0, 1))
        self.rows[1].update(
            flags=["usage_unknown"],
            calls=[{key: val for key, val in self.rows[1]["calls"][0].items() if key.endswith("_sha256")}],
            usage_tokens=None,
            estimated_usd=None,
        )
        pair = paired_resources(summarize(self.plan, self.rows))["pairs"][0]
        self.assertIsNone(pair["panel_minus_single"]["total_tokens"])
