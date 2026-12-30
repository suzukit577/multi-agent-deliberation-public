"""Check graph routing and budget limits."""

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
    """Enforce minimum cycles and bound additional research and user requests."""

    def setUp(self) -> None:
        """Create fresh Standard state for each test."""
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
        """Proceed directly to option design when search is disabled."""
        self.assertEqual(route_after_brief(self.state), "research")
        self.state["web_search_enabled"] = False
        self.assertEqual(route_after_brief(self.state), "deliberate")

    def test_brief_skips_search_without_pending_request(self) -> None:
        """Skip unnecessary tool calls when search is enabled but no request is pending."""
        self.state["research_backlog"] = []

        self.assertEqual(route_after_brief(self.state), "deliberate")

    def test_synthesis_research_request_respects_pass_budget(self) -> None:
        """Stop additional Facilitator research at the configured limit."""
        self.state["deliberation_cycles"] = self.state["min_deliberation_cycles"]
        self.state["synthesis"] = {"needs_more_research": True}
        self.assertEqual(route_after_synthesis(self.state), "research")
        self.state["research_passes"] = self.state["max_research_passes"]
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_standard_revises_once_before_decision_checkpoint(self) -> None:
        """Require revision after the first challenge even when no further research is needed."""
        self.state["deliberation_cycles"] = 1
        self.assertEqual(route_after_synthesis(self.state), "deliberate")
        self.state["deliberation_cycles"] = 2
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_substantive_review_routes_to_same_cycle_response(self) -> None:
        """Request a direct Strategist response only in cycles with a challenge or review concern."""
        self.state["feedback_items"] = [{"id": "F1", "cycle": 1, "severity": "high", "requires_revision": True}]
        self.assertEqual(route_after_challenger(self.state), "respond")

        self.state["feedback_items"] = [{"id": "F2", "cycle": 1, "severity": "low", "requires_revision": False}]
        self.assertEqual(route_after_challenger(self.state), "synthesize")

        self.state["feedback_items"] = []
        self.assertEqual(route_after_challenger(self.state), "synthesize")

    def test_thorough_revises_twice_before_decision_checkpoint(self) -> None:
        """In detailed mode, finish the second revision before final review."""
        state = build_initial_state("複雑な施策を決める", run_profile="thorough", model="gpt-test")
        state["synthesis"] = {"needs_more_research": False}
        state["deliberation_cycles"] = 2
        self.assertEqual(route_after_synthesis(state), "deliberate")
        state["deliberation_cycles"] = 3
        self.assertEqual(route_after_synthesis(state), "checkpoint")

    def test_high_open_issue_uses_only_remaining_automatic_cycle(self) -> None:
        """Continue past the minimum for major issues and return control to the user at the limit."""
        self.state["deliberation_cycles"] = 2
        self.state["issue_ledger"] = [{"id": "I1", "priority": "high", "status": "open"}]
        self.assertEqual(route_after_synthesis(self.state), "deliberate")
        self.state["deliberation_cycles"] = 3
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_resolved_issue_does_not_add_automatic_cycle(self) -> None:
        """Proceed to final review after the minimum when all issues are resolved."""
        self.state["deliberation_cycles"] = 2
        self.state["issue_ledger"] = [{"id": "I1", "priority": "high", "status": "resolved"}]
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_issue_audit_warning_uses_remaining_automatic_cycle(self) -> None:
        """Reconsider gaps in issue coverage within budget even without a major outstanding issue."""
        self.state["deliberation_cycles"] = 2
        self.state["issue_audit"] = {"status": "needs_review"}
        self.assertEqual(route_after_synthesis(self.state), "deliberate")
        self.state["deliberation_cycles"] = 3
        self.assertEqual(route_after_synthesis(self.state), "checkpoint")

    def test_synthesis_completion_increments_deliberation_cycle(self) -> None:
        """Count a cycle only when synthesis finishes."""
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
        """Research additional instructions when possible and compare again at the research pass limit."""
        self.state["decision_action"] = "continue"
        self.assertEqual(route_after_decision(self.state), "research")
        self.state["research_passes"] = self.state["max_research_passes"]
        self.assertEqual(route_after_decision(self.state), "deliberate")
        self.state["decision_action"] = "accept"
        self.assertEqual(route_after_decision(self.state), "finalize")


if __name__ == "__main__":
    unittest.main()
