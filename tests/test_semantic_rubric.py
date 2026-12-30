"""Check the semantic quality scorecard input contract and aggregate scores."""

import unittest

from evaluation.semantic_rubric import DIMENSIONS, summarize_scorecards, validate_scorecard


def scorecard(score: int = 4) -> dict:
    """Build a minimal scorecard with the same rating on every dimension."""
    return {
        "case_id": "market-entry",
        "reviewer": "reviewer-a",
        "model": "gpt-test",
        "profile": "standard",
        "reviewed_at": "2026-10-09T12:00:00Z",
        "scores": {name: score for name in DIMENSIONS},
        "notes": {name: "出力中の具体的な根拠を確認した" for name in DIMENSIONS},
        "blocking_failures": [],
    }


class SemanticRubricTest(unittest.TestCase):
    """Enforce a consistent format for comparing subjective evaluations."""

    def test_summary_averages_each_dimension(self) -> None:
        """Average reviewer scores by dimension and overall."""
        result = summarize_scorecards([scorecard(3), scorecard(5)])

        self.assertEqual(result["scorecard_count"], 2)
        self.assertEqual(result["overall_average"], 4.0)
        self.assertTrue(all(value == 4.0 for value in result["by_dimension"].values()))

    def test_missing_dimension_is_rejected(self) -> None:
        """Require all dimensions so comparisons use the same criteria."""
        payload = scorecard()
        del payload["scores"][DIMENSIONS[0]]

        with self.assertRaisesRegex(ValueError, "Scorecard dimensions do not match"):
            validate_scorecard(payload)

    def test_boolean_is_not_accepted_as_score(self) -> None:
        """Reject booleans as ratings even though Python treats them as integers."""
        payload = scorecard()
        payload["scores"][DIMENSIONS[0]] = True

        with self.assertRaisesRegex(ValueError, "integer from 1 to 5"):
            validate_scorecard(payload)


if __name__ == "__main__":
    unittest.main()
