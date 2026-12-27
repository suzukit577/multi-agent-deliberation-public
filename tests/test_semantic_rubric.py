"""意味品質scorecardの入力契約と集計結果を検証する"""

import unittest

from evaluation.semantic_rubric import DIMENSIONS, summarize_scorecards, validate_scorecard


def scorecard(score: int = 4) -> dict:
    """全評価軸を同じ点数で満たす最小scorecardを返す"""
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
    """主観評価を比較可能な同一契約へ揃える振る舞いを保護する"""

    def test_summary_averages_each_dimension(self) -> None:
        """複数reviewerの点数を評価軸別と全体へ平均する"""
        result = summarize_scorecards([scorecard(3), scorecard(5)])

        self.assertEqual(result["scorecard_count"], 2)
        self.assertEqual(result["overall_average"], 4.0)
        self.assertTrue(all(value == 4.0 for value in result["by_dimension"].values()))

    def test_missing_dimension_is_rejected(self) -> None:
        """評価軸の欠落によって変更前後の比較条件がずれることを防ぐ"""
        payload = scorecard()
        del payload["scores"][DIMENSIONS[0]]

        with self.assertRaisesRegex(ValueError, "Scorecard dimensions do not match"):
            validate_scorecard(payload)

    def test_boolean_is_not_accepted_as_score(self) -> None:
        """Pythonで整数扱いされるbooleanを1点として誤集計しない"""
        payload = scorecard()
        payload["scores"][DIMENSIONS[0]] = True

        with self.assertRaisesRegex(ValueError, "integer from 1 to 5"):
            validate_scorecard(payload)


if __name__ == "__main__":
    unittest.main()
