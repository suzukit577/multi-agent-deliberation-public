"""Check prompt formatting and access to state for each agent."""

import json
import unittest

from agents.challenger import build_challenger_input_prompt
from agents.decision_editor import build_decision_editor_input_prompt
from agents.facilitator import build_brief_input_prompt, build_synthesis_input_prompt
from agents.researcher import build_researcher_input_prompt
from agents.reviewer import build_reviewer_input_prompt
from agents.strategist import build_strategist_input_prompt, build_strategist_response_input_prompt
from deliberation.roles import PERSPECTIVES
from deliberation.state import build_initial_state


class PromptContractTest(unittest.TestCase):
    """Ensure agent prompts use only required context and resolve all variables."""

    def setUp(self) -> None:
        """Create representative state for generating every downstream prompt."""
        self.state = build_initial_state("生成AI導入方法を決める", context="利用率が低い", model="gpt-test")
        self.state["brief"] = {
            "decision_statement": "初期施策を決める",
            "scope": "2部門",
            "desired_output": "推奨案",
            "success_state": "責任者と次の行動が決まる",
            "decision_criteria": ["効果", "費用"],
            "constraints": ["四半期内"],
            "research_questions": ["有効な事例は何か"],
            "selected_perspectives": ["finance", "operations", "risk"],
        }
        self.state["evidence"] = [
            {
                "id": "E1",
                "title": "資料",
                "url": "https://example.com",
                "claim": "段階導入が有効",
                "research_pass": 1,
            }
        ]
        self.state["research_summary"] = "段階導入の事例がある。"
        self.state["options"] = [
            {
                "id": "O1",
                "name": "段階導入",
                "summary": "限定試行",
                "advantages": ["検証可能"],
                "drawbacks": ["時間が必要"],
                "conditions": ["責任者"],
                "evidence_ids": ["E1"],
            }
        ]
        self.state["strategy"] = {"recommended_option_id": "O1", "comparison_summary": "検証を優先"}
        self.state["evaluations"] = [{"perspective_id": "finance", "assessment": "許容可能"}]
        self.state["challenge"] = {"critical_challenges": ["運用負荷"]}
        self.state["deliberation_turns"] = [
            {
                "id": "T3",
                "cycle": 1,
                "speaker": "challenger",
                "speaker_label": "反証担当",
                "recipients": ["strategist"],
                "kind": "challenge",
                "reply_to_ids": ["T2"],
                "feedback_ids": ["F1"],
                "issue_ids": [],
                "evidence_ids": [],
                "content": "運用負荷への対処が不足している。",
            }
        ]
        self.state["issue_ledger"] = [
            {
                "id": "I1",
                "criterion": "費用",
                "issue": "運用責任者が未定",
                "priority": "high",
                "status": "open",
            }
        ]
        self.state["synthesis"] = {"recommendation_id": "O1", "recommendation": "段階導入"}

    def assert_prompt(self, prompt: dict[str, str]) -> None:
        """Check for nonempty system and user messages without unresolved placeholders."""
        self.assertTrue(prompt["system"].strip())
        self.assertTrue(prompt["user"].strip())
        self.assertNotIn("{brief}", prompt["user"])

    def test_duplicate_display_fields_are_removed_only_from_agent_inputs(self) -> None:
        """Omit only display entries matching a finding and keep distinct text and original records."""
        review = dict(
            status="incomplete",
            concerns=["same"],
            conditions=["extra"],
            feedback_items=[dict(category="concern", text="same", severity="high")],
        )
        self.state["evaluations"] = [review]
        self.state["challenge"] = dict(
            critical_challenges=["new-risk"], feedback_items=[dict(category="critical_challenge", text="new-risk")]
        )
        for builder in (
            build_challenger_input_prompt,
            build_strategist_response_input_prompt,
            build_synthesis_input_prompt,
            build_decision_editor_input_prompt,
        ):
            prompt = builder(self.state)["user"]
            self.assertEqual(prompt.count('"same"'), 1)
            self.assertEqual(prompt.count('"new-risk"'), 1)
            self.assertIn('"extra"', prompt)
            self.assertIn('"incomplete"', prompt)
        self.assertEqual(review["concerns"], ["same"])
        self.assertEqual(self.state["challenge"]["critical_challenges"], ["new-risk"])

    def test_compact_context_preserves_text_and_legacy_feedback(self) -> None:
        """Preserve spaces, line breaks and challenges from before structured output."""
        from deliberation.context import feedback_context, prompt_json

        record = {"critical_challenges": ["旧形式  の反証\nline 2"]}
        encoded = prompt_json(feedback_context(record))
        self.assertEqual(json.loads(encoded), record)
        self.assertNotIn("\n", encoded)

    def test_editor_lists_only_supplied_evidence_ids(self):
        """Keep question text and option IDs out of the set of citable source IDs."""
        self.state["brief"]["constraints"] = ["E99"]
        self.state["evidence"].append({"id": "E2", "title": "E3", "claim": "O7"})
        prompt = build_decision_editor_input_prompt(self.state)
        label = "【supporting_evidence_ids に使える資料ID】"
        ids = prompt["user"].split(label)[1].strip().splitlines()[0]
        self.assertEqual(json.loads(ids), ["E1", "E2"])
        self.state["evidence"] = []
        self.assertIn(label + "\n[]", build_decision_editor_input_prompt(self.state)["user"])

    def test_all_role_prompts_are_renderable(self) -> None:
        """Build prompts for all eight responsibilities from representative state."""
        prompts = [
            build_brief_input_prompt(self.state),
            build_researcher_input_prompt(self.state),
            build_strategist_input_prompt(self.state),
            build_strategist_response_input_prompt(self.state),
            build_reviewer_input_prompt(self.state, PERSPECTIVES["finance"]),
            build_challenger_input_prompt(self.state),
            build_synthesis_input_prompt(self.state),
            build_decision_editor_input_prompt(self.state),
        ]

        for prompt in prompts:
            with self.subTest(system=prompt["system"][:20]):
                self.assert_prompt(prompt)

    def test_prompts_preserve_evidence_and_human_directive_boundaries(self) -> None:
        """Pass current and earlier instructions and evidence IDs to every downstream agent."""
        self.state["human_directives"] = [
            {
                "id": "H1",
                "action": "continue",
                "instruction": "導入期限を維持する",
                "target_issue_ids": [],
                "created_cycle": 1,
            },
            {
                "id": "H2",
                "action": "continue",
                "instruction": "費用を優先して再検討する",
                "target_issue_ids": ["I1"],
                "created_cycle": 2,
            },
        ]
        self.state["research_backlog"] = [
            {
                "id": "RQ1",
                "question": "費用事例はあるか",
                "status": "pending",
                "priority": "high",
                "created_cycle": 2,
            }
        ]

        researcher = build_researcher_input_prompt(self.state)["user"]
        researcher_system = build_researcher_input_prompt(self.state)["system"]
        strategist = build_strategist_input_prompt(self.state)["user"]
        strategist_response = build_strategist_response_input_prompt(self.state)["user"]
        reviewer = build_reviewer_input_prompt(self.state, PERSPECTIVES["finance"])["user"]
        challenger = build_challenger_input_prompt(self.state)["user"]
        synthesis = build_synthesis_input_prompt(self.state)["user"]
        decision_editor = build_decision_editor_input_prompt(self.state)["user"]

        self.assertIn("費用を優先", researcher)
        self.assertIn("target_issue_ids", researcher)
        self.assertIn("RQ1", researcher)
        self.assertIn("検討上の前提", researcher_system)
        self.assertIn("外部Evidence", researcher_system)
        self.assertIn("費用を優先", strategist)
        self.assertIn("導入期限を維持", strategist)
        self.assertIn("E1", strategist)
        self.assertIn("運用負荷", strategist)
        self.assertIn("T3", strategist_response)
        self.assertIn("直接回答", strategist_response)
        self.assertIn("運用負荷", challenger)
        self.assertIn("費用を優先", reviewer)
        self.assertIn("費用を優先", challenger)
        self.assertIn("I1", strategist)
        self.assertIn("I1", challenger)
        self.assertIn("I1", synthesis)
        self.assertIn("I1", decision_editor)


if __name__ == "__main__":
    unittest.main()
