"""Check issue ID, count and transition constraints."""

import unittest

from deliberation.issue_audit import normalize_issue_audit
from deliberation.issues import normalize_issue_ledger
from deliberation.state import build_initial_state


class IssueTrackingTest(unittest.TestCase):
    """Preserve issue references across variations in model output."""

    def setUp(self) -> None:
        """Create representative state for option and evidence reference checks."""
        self.state = build_initial_state("導入方針を決める", model="gpt-test")
        self.state["brief"] = {"decision_criteria": ["期待効果", "実現可能性", "主要リスク"]}
        self.state["options"] = [{"id": "O1", "name": "限定導入"}]
        self.state["evidence"] = [{"id": "E1", "title": "資料"}]

    def test_initial_cycle_registers_at_most_three_valid_issues(self) -> None:
        """Assign IDs to at most three initial issues and remove unknown references."""
        updates = [
            {
                "criterion": "実現可能性",
                "issue": f"論点{index}",
                "decision_impact": "判断に影響する",
                "priority": "high",
                "status": "open",
                "raised_by": "Risk",
                "affected_option_ids": ["O1", "O9"],
                "evidence_ids": ["E1", "E9"],
            }
            for index in range(4)
        ]

        result = normalize_issue_ledger(updates, self.state)

        self.assertEqual([item["id"] for item in result], ["I1", "I2", "I3"])
        self.assertEqual(result[0]["affected_option_ids"], ["O1"])
        self.assertEqual(result[0]["evidence_ids"], ["E1"])
        self.assertEqual(result[0]["criterion"], "実現可能性")

    def test_later_cycle_preserves_omitted_issue_and_limits_new_issue(self) -> None:
        """Preserve existing issues omitted from an update and add at most one new issue."""
        self.state["issue_ledger"] = [
            {
                "id": "I1",
                "criterion": "実現可能性",
                "issue": "責任者が未定",
                "decision_impact": "実行できない",
                "priority": "high",
                "status": "open",
                "raised_by": "Operations",
                "affected_option_ids": ["O1"],
                "resolution": "",
                "evidence_ids": [],
                "created_cycle": 1,
                "updated_cycle": 1,
            }
        ]
        updates = [
            {"issue": "費用が不明", "decision_impact": "予算判断に影響", "status": "open"},
            {"issue": "期間が不明", "decision_impact": "日程判断に影響", "status": "open"},
        ]

        result = normalize_issue_ledger(updates, self.state)

        self.assertEqual([item["id"] for item in result], ["I1", "I2"])
        self.assertEqual(result[0]["issue"], "責任者が未定")

    def test_resolution_without_reason_stays_open(self) -> None:
        """Reopen issues marked resolved without supporting reasons."""
        self.state["issue_ledger"] = [
            {
                "id": "I1",
                "issue": "責任者が未定",
                "priority": "high",
                "status": "open",
                "created_cycle": 1,
            }
        ]

        result = normalize_issue_ledger(
            [{"id": "I1", "issue": "責任者が未定", "status": "resolved", "resolution": ""}],
            self.state,
        )

        self.assertEqual(result[0]["status"], "open")

    def test_audit_links_criteria_to_open_issues(self) -> None:
        """Reconcile criterion assessments with issue IDs and report readiness when no warnings remain."""
        ledger = [
            {
                "id": "I1",
                "criterion": "主要リスク",
                "issue": "停止条件をどの水準にするか？",
                "status": "open",
            }
        ]
        raw = {
            "criterion_coverage": [
                {"criterion": "期待効果", "status": "clear", "assessment": "効果は比較済み"},
                {"criterion": "実現可能性", "status": "clear", "assessment": "成立条件は確認済み"},
                {"criterion": "主要リスク", "status": "clear", "assessment": "停止条件が未決定"},
            ],
            "overlap_warnings": [],
            "clarity_warnings": [],
        }

        audit = normalize_issue_audit(raw, self.state, ledger)

        risk = audit["criterion_coverage"][2]
        self.assertEqual(risk["status"], "tracked")
        self.assertEqual(risk["issue_ids"], ["I1"])
        self.assertEqual(audit["status"], "ready")

    def test_audit_exposes_unclassified_issue_and_missing_criterion_review(self) -> None:
        """Flag unknown or unassessed criteria for review."""
        ledger = normalize_issue_ledger(
            [{"criterion": "費用", "issue": "予算上限はいくらか？", "status": "open"}],
            self.state,
        )

        audit = normalize_issue_audit({}, self.state, ledger)

        self.assertEqual(ledger[0]["criterion"], "未分類")
        self.assertEqual(audit["status"], "needs_review")
        self.assertTrue(all(item["status"] == "uncertain" for item in audit["criterion_coverage"]))
        self.assertIn("I1", audit["clarity_warnings"][0])

    def test_cross_cutting_issue_can_cover_multiple_criteria(self) -> None:
        """Reference cross-cutting issues by the same ID across criteria to avoid duplicates."""
        ledger = [{"id": "I1", "criterion": "横断", "status": "open"}]
        raw = {
            "criterion_coverage": [
                {
                    "criterion": criterion,
                    "status": "tracked" if criterion != "期待効果" else "clear",
                    "assessment": "確認済み",
                    "issue_ids": ["I1"] if criterion != "期待効果" else [],
                }
                for criterion in self.state["brief"]["decision_criteria"]
            ]
        }

        audit = normalize_issue_audit(raw, self.state, ledger)

        self.assertEqual(audit["status"], "ready")
        self.assertEqual(audit["criterion_coverage"][1]["issue_ids"], ["I1"])


if __name__ == "__main__":
    unittest.main()
