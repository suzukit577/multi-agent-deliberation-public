"""Check research backlog and user instruction priorities and transitions."""

import unittest

from deliberation.human_directives import append_human_directive, human_directives_context
from deliberation.research_backlog import (
    complete_research_requests,
    initialize_research_backlog,
    merge_research_requests,
    pending_research_requests,
)
from deliberation.state import build_initial_state


class ResearchContextTest(unittest.TestCase):
    """Keep research and user input bounded and traceable in state."""

    def setUp(self) -> None:
        """Build minimal state for adding research requests and issue references."""
        self.state = build_initial_state("導入可否を判断する", model="gpt-test")
        self.state["issue_ledger"] = [{"id": "I1", "status": "open", "issue": "費用を確認できるか"}]
        self.state["feedback_items"] = [{"id": "F1", "cycle": 1}]

    def test_latest_human_directive_is_explicitly_prioritized(self) -> None:
        """Keep earlier instructions and distinguish ongoing conditions from the latest request."""
        self.state["human_directives"] = append_human_directive(self.state, "期限を守る", [], "continue")
        self.state["human_directives"] = append_human_directive(self.state, "費用を優先する", ["I1"], "continue")

        context = human_directives_context(self.state)

        self.assertEqual(context["latest"]["instruction"], "費用を優先する")
        self.assertEqual(context["latest"]["target_issues"][0]["id"], "I1")
        self.assertEqual(context["prior"][0]["instruction"], "期限を守る")
        self.assertIn("最新", context["priority_rule"])

    def test_backlog_uses_stable_ids_and_only_citations_answer_requests(self) -> None:
        """Deduplicate research requests and require cited evidence to mark them answered."""
        self.state["research_backlog"] = initialize_research_backlog({
            "research_questions": ["費用事例はあるか", "導入期間はどの程度か"]
        })
        self.state["research_backlog"] = merge_research_requests(
            self.state,
            [
                {
                    "question": "費用事例はあるか",
                    "reason": "F1で不足",
                    "priority": "high",
                    "issue_ids": ["I1"],
                    "feedback_ids": ["F1"],
                }
            ],
        )

        pending = pending_research_requests(self.state)
        completed = complete_research_requests(
            self.state["research_backlog"],
            ["RQ1", "RQ2"],
            [{"id": "E1", "research_question_ids": ["RQ1"]}],
            1,
        )

        self.assertEqual(len(self.state["research_backlog"]), 2)
        self.assertEqual(pending[0]["id"], "RQ1")
        self.assertEqual(completed[0]["status"], "answered")
        self.assertEqual(completed[0]["evidence_ids"], ["E1"])
        self.assertEqual(completed[1]["status"], "unresolved")

    def test_disabled_search_marks_brief_requests_unresolved(self) -> None:
        """Leave no unscheduled requests pending when search is disabled."""
        backlog = initialize_research_backlog(
            {"research_questions": ["市場事例はあるか"]},
            search_enabled=False,
        )

        self.assertEqual(backlog[0]["status"], "unresolved")


if __name__ == "__main__":
    unittest.main()
