"""Check the headless CLI input contract."""

import unittest

from cli import build_parser
from settings import settings
from utils.examples import load_examples


class CliContractTest(unittest.TestCase):
    """Check argument handling and example loading without model calls."""

    def test_example_can_be_selected(self) -> None:
        """Resolve a bundled example ID as CLI input."""
        example_id = next(iter(load_examples()))
        args = build_parser().parse_args(["--example", example_id, "--profile", "focused"])

        self.assertEqual(args.example, example_id)
        self.assertEqual(args.profile, "focused")
        self.assertEqual(args.reasoning_effort, settings.openai_reasoning_effort)
        self.assertTrue(load_examples()[example_id][1])

    def test_public_examples_are_explicitly_synthetic(self) -> None:
        """Check all eight public examples for fictional labels and required decision fields."""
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
