"""Multi-Agent Deliberationのstate初期化と実行プロファイルを検証する"""

import unittest

from deliberation.state import build_initial_state
from llm.model_config import normalize_reasoning_effort, reasoning_effort_for_model
from services.discussion_models import RunRequest


class DeliberationStateTest(unittest.TestCase):
    """熟議budgetとOpenAI設定がrun開始時に固定されることを保護する"""

    def test_standard_profile_initializes_bounded_workflow(self) -> None:
        """Standardが3視点・最低2cycle・2調査・2回の人間継続に制限される"""
        state = build_initial_state(
            "生成AI施策を決める",
            context="背景",
            constraints=["予算内"],
            stakeholders=["利用部門"],
            run_profile="standard",
            model="gpt-test",
            reasoning_effort="medium",
        )

        self.assertEqual(state["reviewer_count"], 3)
        self.assertEqual(state["min_deliberation_cycles"], 2)
        self.assertEqual(state["max_deliberation_cycles"], 3)
        self.assertEqual(state["deliberation_cycles"], 0)
        self.assertEqual(state["max_research_passes"], 2)
        self.assertEqual(state["max_human_continuations"], 2)
        self.assertEqual(state["model"], "gpt-test")
        self.assertEqual(state["evidence"], [])
        self.assertEqual(state["research_backlog"], [])
        self.assertEqual(state["human_directives"], [])
        self.assertEqual(state["deliberation_turns"], [])
        self.assertEqual(state["issue_audit"], {})

    def test_unknown_profile_and_reasoning_use_stable_defaults(self) -> None:
        """外部入力の未知値がgraph内へ流れず、既定値へ正規化される"""
        state = build_initial_state("判断", run_profile="unknown", reasoning_effort="extreme")

        self.assertEqual(state["run_profile"], "standard")
        self.assertEqual(normalize_reasoning_effort("extreme"), "low")
        self.assertEqual(reasoning_effort_for_model("gpt-6.1-sol", "none"), "low")
        self.assertEqual(reasoning_effort_for_model("gpt-6-luna", "none"), "none")

    def test_run_request_resolves_reasoning_for_every_agent(self) -> None:
        """Web検索を含む全agentがモデル対応済みの推論強度を共有する"""
        request = RunRequest(
            question="判断",
            context="",
            constraints=[],
            stakeholders=[],
            run_profile="standard",
            model="gpt-6.1-sol",
            reasoning_effort="none",
        )

        self.assertEqual(request.reasoning_effort, "low")

    def test_context_preserves_paragraphs_for_prompt_input(self) -> None:
        """長い背景の論理区分をpromptへ渡す前に失わない"""
        state = build_initial_state("判断", context="前提A\n\n例外B", model="gpt-test")

        self.assertEqual(state["context"], "前提A\n\n例外B")

    def test_thorough_profile_allows_three_bounded_iterations(self) -> None:
        """詳細モードが最低3cycleを保証し、追加処理を3回までに制限する"""
        state = build_initial_state("複雑な判断", run_profile="thorough", model="gpt-test")

        self.assertEqual(state["reviewer_count"], 3)
        self.assertEqual(state["min_deliberation_cycles"], 3)
        self.assertEqual(state["max_deliberation_cycles"], 4)
        self.assertEqual(state["max_research_passes"], 3)
        self.assertEqual(state["max_human_continuations"], 3)


if __name__ == "__main__":
    unittest.main()
