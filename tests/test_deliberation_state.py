"""Check deliberation state initialization and run profiles."""

import unittest

from deliberation.state import build_initial_state
from llm.model_config import normalize_reasoning_effort, reasoning_effort_for_model
from services.discussion_models import RunRequest


class DeliberationStateTest(unittest.TestCase):
    """Fix budgets and OpenAI settings at startup."""

    def test_standard_profile_initializes_bounded_workflow(self) -> None:
        """Check Standard with three perspectives, two to three cycles and caps of two research passes and two user continuations."""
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
        """Map unknown input values to defaults before graph execution."""
        state = build_initial_state("判断", run_profile="unknown", reasoning_effort="extreme")

        self.assertEqual(state["run_profile"], "standard")
        self.assertEqual(normalize_reasoning_effort("extreme"), "low")
        self.assertEqual(reasoning_effort_for_model("gpt-6.1-sol", "none"), "low")
        self.assertEqual(reasoning_effort_for_model("gpt-6-luna", "none"), "none")

    def test_run_request_resolves_reasoning_for_every_agent(self) -> None:
        """Share a supported reasoning effort across all agents including web search."""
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
        """Preserve paragraph structure in long background text passed to prompts."""
        state = build_initial_state("判断", context="前提A\n\n例外B", model="gpt-test")

        self.assertEqual(state["context"], "前提A\n\n例外B")

    def test_thorough_profile_allows_three_bounded_iterations(self) -> None:
        """Check Thorough with three to four cycles and caps of three research passes and three user continuations."""
        state = build_initial_state("複雑な判断", run_profile="thorough", model="gpt-test")

        self.assertEqual(state["reviewer_count"], 3)
        self.assertEqual(state["min_deliberation_cycles"], 3)
        self.assertEqual(state["max_deliberation_cycles"], 4)
        self.assertEqual(state["max_research_passes"], 3)
        self.assertEqual(state["max_human_continuations"], 3)


if __name__ == "__main__":
    unittest.main()
