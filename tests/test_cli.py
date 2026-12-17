"""ヘッドレスCLIの入力契約を検証する"""

import unittest

from cli import build_parser
from settings import settings
from utils.examples import load_examples


class CliContractTest(unittest.TestCase):
    """LLMを呼ばずに引数と例題読込を確認する"""

    def test_example_can_be_selected(self) -> None:
        """同梱例題IDをCLIの入力として解決できる"""
        example_id = next(iter(load_examples()))
        args = build_parser().parse_args(["--example", example_id, "--profile", "focused"])

        self.assertEqual(args.example, example_id)
        self.assertEqual(args.profile, "focused")
        self.assertEqual(args.reasoning_effort, settings.openai_reasoning_effort)
        self.assertTrue(load_examples()[example_id][1])

    def test_public_examples_are_explicitly_synthetic(self) -> None:
        """公開用例題が8件揃い、創作表記と意思決定に必要な構造を維持する"""
        examples = load_examples()
        required_sections = (
            "Decision",
            "Background",
            "Options",
            "Constraints",
            "Criteria",
            "Requested output",
        )

        self.assertEqual(len(examples), 8)
        for example_id, (label, text) in examples.items():
            with self.subTest(example_id=example_id):
                self.assertTrue(label)
                self.assertIn("All organizations and figures in this example are fictional.", text)
                self.assertNotIn("XXX", text)
                self.assertLessEqual(len(text), settings.max_question_length)
                for section in required_sections:
                    self.assertIn(section, text)


if __name__ == "__main__":
    unittest.main()
