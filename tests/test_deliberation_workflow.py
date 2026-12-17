"""熟議グラフの条件分岐とbudget上限を検証する"""

import unittest
from unittest.mock import patch

from deliberation.nodes import node_facilitator_synthesis
from deliberation.state import build_initial_state
from deliberation.workflow import (
    route_after_brief,
    route_after_challenger,
    route_after_decision,
    route_after_synthesis,
)


class DeliberationWorkflowTest(unittest.TestCase):
    """最低検討回数を満たし、調査と人間の追加検討が無限化しないことを保護する"""

    def setUp(self) -> None:
        """各テスト用にStandardの初期stateを作る"""
        self.state = build_initial_state("施策を決める", model="gpt-test")
        self.state["synthesis"] = {"needs_more_research": False}
        self.state["research_backlog"] = [
            {
                "id": "RQ1",
                "question": "事例はあるか",
                "status": "pending",
                "priority": "medium",
                "created_cycle": 0,
            }
        ]

    def test_brief_routes_around_optional_web_search(self) -> None:
        """検索無効時はResearcherを呼ばずに選択肢設計へ進む"""
        self.assertEqual(route_after_brief(self.state), "research")
        self.state["web_search_enabled"] = False
        self.assertEqual(route_after_brief(self.state), "deliberate")

    def test_brief_skips_search_without_pending_request(self) -> None:
        """Web検索が有効でも調査要求がなければ不要なtool callを行わない"""
        self.state["research_backlog"] = []

        self.assertEqual(route_after_brief(self.state), "deliberate")

    def test_synthesis_research_request_respects_pass_budget(self) -> None:
        """Facilitatorの追加調査要求を設定上限で打ち切る"""
        self.state["deliberation_cycles"] = self.state["min_deliberation_cycles"]
        self.state["synthesis"] = {"needs_more_research": True}
        self.assertEqual(route_after_synthesis(self.state), "research")
        self.state["research_passes"] = self.state["max_research_passes"]
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_standard_revises_once_before_decision_checkpoint(self) -> None:
        """追加調査が不要でも初回反証後の再設計を省略しない"""
        self.state["deliberation_cycles"] = 1
        self.assertEqual(route_after_synthesis(self.state), "deliberate")
        self.state["deliberation_cycles"] = 2
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_substantive_review_routes_to_same_cycle_response(self) -> None:
        """反証またはreview懸念があるcycleだけStrategistの直接回答を追加する"""
        self.state["feedback_items"] = [{"id": "F1", "cycle": 1, "severity": "high", "requires_revision": True}]
        self.assertEqual(route_after_challenger(self.state), "respond")

        self.state["feedback_items"] = [{"id": "F2", "cycle": 1, "severity": "low", "requires_revision": False}]
        self.assertEqual(route_after_challenger(self.state), "synthesize")

        self.state["feedback_items"] = []
        self.assertEqual(route_after_challenger(self.state), "synthesize")

    def test_thorough_revises_twice_before_decision_checkpoint(self) -> None:
        """詳細モードが2回目の再設計を終えるまで最終確認へ進まない"""
        state = build_initial_state("複雑な施策を決める", run_profile="thorough", model="gpt-test")
        state["synthesis"] = {"needs_more_research": False}
        state["deliberation_cycles"] = 2
        self.assertEqual(route_after_synthesis(state), "deliberate")
        state["deliberation_cycles"] = 3
        self.assertEqual(route_after_synthesis(state), "checkpoint")

    def test_high_open_issue_uses_only_remaining_automatic_cycle(self) -> None:
        """最低回数後も重大論点が残れば続け、最大回数で人間へ制御を戻す"""
        self.state["deliberation_cycles"] = 2
        self.state["issue_ledger"] = [{"id": "I1", "priority": "high", "status": "open"}]
        self.assertEqual(route_after_synthesis(self.state), "deliberate")
        self.state["deliberation_cycles"] = 3
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_resolved_issue_does_not_add_automatic_cycle(self) -> None:
        """解決済み論点だけなら最低回数後に最終確認へ進む"""
        self.state["deliberation_cycles"] = 2
        self.state["issue_ledger"] = [{"id": "I1", "priority": "high", "status": "resolved"}]
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_issue_audit_warning_uses_remaining_automatic_cycle(self) -> None:
        """重大論点がなくても、論点設計の抜けがあれば上限内で再検討する"""
        self.state["deliberation_cycles"] = 2
        self.state["issue_audit"] = {"status": "needs_review"}
        self.assertEqual(route_after_synthesis(self.state), "deliberate")
        self.state["deliberation_cycles"] = 3
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_synthesis_completion_increments_deliberation_cycle(self) -> None:
        """検討回数を途中nodeではなくSynthesis完了時だけ加算する"""
        with (
            patch("deliberation.nodes._llm"),
            patch(
                "deliberation.nodes.run_synthesis",
                return_value=({"needs_more_research": False}, {"structured_ok": True}),
            ),
        ):
            update = node_facilitator_synthesis(self.state)

        self.assertEqual(update["deliberation_cycles"], 1)

    def test_human_continue_uses_research_only_when_budget_remains(self) -> None:
        """人間の追加指示は可能なら再調査し、枯渇後は再比較へ進む"""
        self.state["decision_action"] = "continue"
        self.assertEqual(route_after_decision(self.state), "research")
        self.state["research_passes"] = self.state["max_research_passes"]
        self.assertEqual(route_after_decision(self.state), "deliberate")
        self.state["decision_action"] = "accept"
        self.assertEqual(route_after_decision(self.state), "finalize")


if __name__ == "__main__":
    unittest.main()
