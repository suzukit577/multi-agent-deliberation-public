"""Check agent turn IDs, replies and reference integrity."""

import unittest

from deliberation.feedback import attach_feedback_ids, build_feedback_items
from deliberation.state import build_initial_state
from deliberation.turn_updates import (
    turns_after_challenge,
    turns_after_human_directive,
    turns_after_reviews,
    turns_after_strategy,
    turns_after_synthesis,
)
from deliberation.turns import append_turn


class DeliberationTurnsTest(unittest.TestCase):
    """Keep the conversation built from structured output bounded and traceable."""

    def setUp(self) -> None:
        """Create minimal state for checking replies and evidence references."""
        self.state = build_initial_state("限定導入を判断する", model="gpt-test")
        self.state["evidence"] = [{"id": "E1", "claim": "小規模試行で検証できる"}]
        self.options = [{"id": "O1", "name": "限定導入", "evidence_ids": ["E1"]}]
        self.strategy = {
            "recommended_option_id": "O1",
            "comparison_summary": "リスクを限定して検証できる。",
            "issue_responses": [],
        }

    def test_cycle_builds_traceable_reply_chain(self) -> None:
        """Link proposals, reviews, challenges, responses and synthesis through unique turn IDs."""
        self.state["deliberation_turns"] = turns_after_strategy(self.state, self.options, self.strategy, response=False)
        evaluations = [
            {
                "perspective_label": "財務",
                "assessment": "費用上限が必要",
                "feedback_items": [
                    {
                        "category": "condition",
                        "text": "費用上限を定める",
                        "severity": "medium",
                        "requires_revision": True,
                        "affected_option_ids": ["O1"],
                        "evidence_ids": [],
                    }
                ],
            }
        ]
        self.state["evaluations"] = evaluations
        self.state["deliberation_turns"] = turns_after_reviews(self.state, evaluations)
        self.state["challenge"] = {
            "critical_challenges": ["停止条件がない"],
            "feedback_items": [
                {
                    "category": "revision_request",
                    "text": "停止条件を追加する",
                    "severity": "high",
                    "requires_revision": True,
                    "affected_option_ids": ["O1"],
                    "evidence_ids": [],
                }
            ],
        }
        self.state["deliberation_turns"] = turns_after_challenge(self.state, self.state["challenge"])
        feedback_items = build_feedback_items(
            self.state,
            self.state["challenge"],
            self.state["deliberation_turns"],
        )
        self.state["feedback_items"] = feedback_items
        self.state["deliberation_turns"] = attach_feedback_ids(self.state["deliberation_turns"], feedback_items)
        self.strategy["feedback_responses"] = [
            {"feedback_id": "F1", "response": "費用上限を追加した。", "change": "成立条件へ追記"},
            {"feedback_id": "F2", "response": "停止条件を追加した。", "change": "試行条件へ追記"},
        ]
        self.state["deliberation_turns"] = turns_after_strategy(self.state, self.options, self.strategy, response=True)
        issue_ledger = [{"id": "I1", "status": "open"}]
        turns = turns_after_synthesis(
            self.state,
            {"recommendation": "限定導入", "rationale": "停止条件を加える"},
            issue_ledger,
        )

        self.assertEqual([item["id"] for item in turns], ["T1", "T2", "T3", "T4", "T5"])
        self.assertEqual(turns[1]["reply_to_ids"], ["T1"])
        self.assertEqual(turns[2]["reply_to_ids"], ["T1"])
        self.assertEqual(turns[3]["reply_to_ids"], ["T2", "T3"])
        self.assertEqual(turns[4]["reply_to_ids"], ["T4", "T3"])
        self.assertEqual(turns[1]["feedback_ids"], ["F1"])
        self.assertEqual(turns[2]["feedback_ids"], ["F2"])
        self.assertEqual(turns[3]["feedback_ids"], ["F1", "F2"])
        self.assertEqual(turns[0]["evidence_ids"], ["E1"])
        self.assertEqual(turns[4]["issue_ids"], ["I1"])

        self.state["deliberation_turns"] = turns
        self.state["issue_ledger"] = issue_ledger
        self.state["deliberation_cycles"] = 1
        human_turns = turns_after_human_directive(self.state, "I1の停止条件を再検討する。", ["I1"])
        self.assertEqual(human_turns[-1]["kind"], "human")
        self.assertEqual(human_turns[-1]["reply_to_ids"], ["T5"])
        self.assertEqual(human_turns[-1]["issue_ids"], ["I1"])

    def test_feedback_lifetime_follows_visible_source_turns(self) -> None:
        """Preserve feedback references for visible turns when long discussions reach the history limit."""
        turns = [{"id": f"T{number}", "cycle": 1, "speaker": "review_panel"} for number in range(1, 41)]
        self.state["deliberation_cycles"] = 1
        self.state["deliberation_turns"] = turns
        self.state["feedback_items"] = [
            {
                "id": f"F{number}",
                "cycle": 1,
                "source_turn_id": f"T{number}",
                "severity": "medium",
                "requires_revision": True,
            }
            for number in range(1, 41)
        ] + [
            {
                "id": "F41",
                "cycle": 1,
                "source_turn_id": "T0",
                "severity": "medium",
                "requires_revision": True,
            }
        ]

        feedback = build_feedback_items(self.state, {}, turns)
        attached = attach_feedback_ids(turns, feedback)

        self.assertEqual(len(feedback), 40)
        self.assertEqual(feedback[-1]["id"], "F40")
        self.assertEqual(attached[-1]["feedback_ids"], ["F40"])

    def test_long_display_turn_marks_omitted_text(self) -> None:
        """Make truncation at the display limit distinguishable from normal completion."""
        turns = append_turn(
            self.state,
            speaker="strategist",
            speaker_label="選択肢設計",
            recipients=["challenger"],
            kind="proposal",
            content="前提を確認する。" + "詳細な比較を続ける。" * 200,
        )

        self.assertTrue(turns[-1]["content"].endswith("…"))


if __name__ == "__main__":
    unittest.main()
