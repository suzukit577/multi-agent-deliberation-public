"""Feedback Item、複数返信、Human targetの決定論的な契約を検証する"""

import unittest
from unittest.mock import patch

from deliberation.feedback import actionable_feedback_items, normalize_feedback_responses
from deliberation.state import build_initial_state
from evaluation.trace_quality import evaluate_trace
from services.discussion_models import DiscussionSnapshot
from services.discussion_runner import DiscussionRunner


class FeedbackFlowTest(unittest.TestCase):
    """重要指摘だけが再設計対象となり、回答漏れを検出できることを保護する"""

    def setUp(self) -> None:
        """同一cycleに重要度の異なるFeedbackを持つstateを作る"""
        self.state = build_initial_state("限定導入を判断する", model="gpt-test")
        self.state["options"] = [{"id": "O1", "name": "限定導入"}]
        self.state["feedback_items"] = [
            {"id": "F1", "cycle": 1, "severity": "high", "requires_revision": True},
            {"id": "F2", "cycle": 1, "severity": "low", "requires_revision": False},
        ]

    def test_only_actionable_feedback_requires_response(self) -> None:
        """lowの改善候補を追加LLM呼び出しの必須回答へ昇格させない"""
        self.assertEqual([item["id"] for item in actionable_feedback_items(self.state)], ["F1"])

        responses, audit = normalize_feedback_responses(
            self.state,
            [{"feedback_id": "F1", "response": "停止条件を追加した", "affected_option_ids": ["O1"]}],
            {"O1"},
        )

        self.assertEqual(responses[0]["feedback_id"], "F1")
        self.assertEqual(audit["status"], "complete")
        self.assertEqual(audit["unanswered_ids"], [])

    def test_trace_evaluator_detects_missing_response_and_bad_reference(self) -> None:
        """trace評価が未回答Feedbackと存在しない返信先を失敗として返す"""
        self.state["deliberation_turns"] = [
            {
                "id": "T1",
                "kind": "challenge",
                "reply_to_ids": ["T9"],
                "feedback_ids": ["F1"],
                "issue_ids": [],
                "evidence_ids": [],
            }
        ]
        result = evaluate_trace({"state": self.state})
        checks = {item["name"]: item for item in result["checks"]}

        self.assertFalse(checks["feedback_coverage"]["passed"])
        self.assertFalse(checks["reply_integrity"]["passed"])

    def test_uncertain_criterion_does_not_count_as_covered(self) -> None:
        """判断基準名が存在しても監査状態uncertainなら網羅済みと採点しない"""
        self.state["brief"] = {"decision_criteria": ["実現可能性"]}
        self.state["issue_audit"] = {
            "criterion_coverage": [
                {"criterion": "実現可能性", "status": "uncertain", "assessment": "評価不足", "issue_ids": []}
            ]
        }

        result = evaluate_trace({"state": self.state})
        check = next(item for item in result["checks"] if item["name"] == "criteria_coverage")

        self.assertEqual(check["score"], 0.0)
        self.assertEqual(check["details"]["uncertain"], ["実現可能性"])

    def test_resume_rejects_non_open_target_issue(self) -> None:
        """追加検討が解決済みまたは未知の論点IDを参照できない"""
        self.state["issue_ledger"] = [{"id": "I1", "status": "resolved"}]
        snapshot = DiscussionSnapshot(
            "thread-1",
            self.state,
            "decision_review",
            {"kind": "decision", "can_continue": True},
        )
        runner = DiscussionRunner(object())

        with (
            patch.object(runner, "_resume"),
            patch.object(runner, "_snapshot_after_resume", return_value=snapshot),
            self.assertRaisesRegex(ValueError, "open issues"),
        ):
            runner.resume_decision(snapshot, "continue", "再確認する", ["I1"])

    def test_resume_requires_instruction_for_continuation(self) -> None:
        """対象論点を選ばない場合でも、目的のない追加cycleを開始しない"""
        snapshot = DiscussionSnapshot(
            "thread-1",
            self.state,
            "decision_review",
            {"kind": "decision", "can_continue": True},
        )
        runner = DiscussionRunner(object())

        with self.assertRaisesRegex(ValueError, "Enter instructions"):
            runner.resume_decision(snapshot, "continue", "", [])

    def test_review_panel_raw_output_is_grouped_by_perspective(self) -> None:
        """並列レビューのraw出力を混線させず専門視点ごとに監査可能にする"""
        raw = DiscussionRunner._raw_output([], {"risk": ["{", "}"], "operations": ["[]"]})

        self.assertEqual(raw, "[risk]\n{}\n\n[operations]\n[]")
        self.assertEqual(DiscussionRunner._reviewer_id({"tags": ["reviewer:risk"]}), "risk")


if __name__ == "__main__":
    unittest.main()
