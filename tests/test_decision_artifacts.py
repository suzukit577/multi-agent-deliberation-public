"""Check Decision Record artifacts and metric aggregation."""

import json
import unittest

from deliberation.state import build_initial_state
from utils.decision_artifacts import build_markdown_report, build_trace_json, summarize_metrics


class DecisionArtifactsTest(unittest.TestCase):
    """Preserve evidence, dissent and actions in downloads."""

    def test_report_contains_clickable_evidence_and_actions(self) -> None:
        """Export evidence URLs and actions with owners and timing to Markdown."""
        state = build_initial_state("導入方法を決める", model="gpt-test")
        state["brief"] = {"decision_statement": "段階導入を判断する"}
        state["evidence"] = [
            {
                "id": "E1",
                "title": "一次資料",
                "url": "https://example.com",
                "claim": "有効性を示す",
                "research_pass": 1,
            }
        ]
        state["research_backlog"] = [
            {
                "id": "RQ2",
                "question": "費用根拠を確認できるか",
                "reason": "費用判断に必要",
                "priority": "high",
                "status": "unresolved",
                "evidence_ids": [],
            }
        ]
        state["issue_ledger"] = [
            {
                "id": "I1",
                "criterion": "実現可能性",
                "issue": "運用責任者が未定",
                "priority": "high",
                "status": "resolved",
                "resolution": "運用部長を責任者とした",
            }
        ]
        state["issue_audit"] = {
            "status": "ready",
            "criterion_coverage": [
                {
                    "criterion": "実現可能性",
                    "status": "tracked",
                    "assessment": "責任者を決定済み",
                    "issue_ids": ["I1"],
                }
            ],
            "overlap_warnings": [],
            "clarity_warnings": [],
        }
        state["final_report"] = {
            "recommendation": "限定導入する",
            "rationale": "検証可能性を優先する",
            "dissenting_views": ["運用負荷が残る"],
            "assumptions_and_risks": ["担当者を確保できる"],
            "remaining_questions": ["費用"],
            "open_issue_ids": ["I2"],
            "unresolved_research_request_ids": ["RQ2"],
            "warnings": ["検索結果が不完全"],
            "missing_review_perspective_ids": ["risk"],
            "action_items": [{"action": "試行する", "owner": "運用責任者", "timing": "今月"}],
        }

        report = build_markdown_report(state, [])
        trace = json.loads(
            build_trace_json(
                state,
                [],
                [
                    {
                        "id": "intervention-1",
                        "type": "decision_submission",
                        "created_at": "2026-10-03T00:00:00Z",
                        "data": {"action": "accept", "feedback": ""},
                    }
                ],
            )
        )

        self.assertIn("[一次資料](https://example.com)", report)
        self.assertIn("[I1] **Resolved / high**", report)
        self.assertIn("(実現可能性)", report)
        self.assertIn("## Issue Design Check", report)
        self.assertIn("運用部長を責任者とした", report)
        self.assertIn("Owner: 運用責任者", report)
        self.assertIn("## Research Backlog", report)
        self.assertIn("### Missing review perspectives", report)
        self.assertIn("- risk", report)
        self.assertEqual(trace["interventions"][0]["type"], "decision_submission")
        self.assertEqual(trace["interventions"][0]["data"]["action"], "accept")

    def test_report_translates_reserved_criteria_without_changing_trace(self) -> None:
        """Translate only reserved register values and preserve entered criteria and run records."""
        state = build_initial_state("Choose a trial", model="gpt-test")
        criteria = ["横断", "未分類", "主要リスク"]
        state["issue_ledger"] = [{"id": f"I{n}", "criterion": criterion} for n, criterion in enumerate(criteria, 1)]

        report = build_markdown_report(state, [])
        trace = json.loads(build_trace_json(state, [], []))

        self.assertIn(r"(Cross\-cutting)", report)
        self.assertIn("(Unclassified)", report)
        self.assertIn("(主要リスク)", report)
        self.assertEqual([item["criterion"] for item in trace["state"]["issue_ledger"]], criteria)

    def test_metrics_are_aggregated_by_role(self) -> None:
        """Sum tokens and duration by role and across calls."""
        summary = summarize_metrics({
            "researcher": [{"prompt_tokens": 10, "eval_tokens": 5, "llm_call_ms": 100, "eval_ms": 50}],
            "strategist": [{"prompt_tokens": 20, "eval_tokens": 7, "llm_call_ms": 200, "eval_ms": 100}],
        })

        self.assertEqual(summary["calls"], 2)
        self.assertEqual(summary["prompt_tokens"], 30)
        self.assertEqual(summary["slowest_role"], "strategist")

    def test_evidence_title_cannot_break_markdown_link(self) -> None:
        """Escape brackets in web titles to prevent unintended links or images."""
        state = build_initial_state("導入方法を決める", model="gpt-test")
        state["evidence"] = [
            {
                "id": "E1",
                "title": "資料](https://attacker.example)",
                "url": "https://example.com/report_(2026)",
                "claim": "確認済み",
            }
        ]

        report = build_markdown_report(state, [])

        self.assertIn(r"[資料\]\(https://attacker\.example\)]", report)
        self.assertIn("https://example.com/report_%282026%29", report)
        self.assertNotIn("[資料](https://attacker.example)", report)


if __name__ == "__main__":
    unittest.main()
