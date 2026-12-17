"""共通メトリクスと成果物生成のテスト"""

import unittest
from types import SimpleNamespace

from utils.llm_metrics import (
    aggregate_parallel_metrics,
    content_to_text,
    extract_metrics,
    extract_responses_metrics,
    failed_metrics,
    mark_structured_result,
)


class MetricsTest(unittest.TestCase):
    """OpenAI応答のusageとcontent blockを共通形式へ変換できることを検証する"""

    def test_openai_usage_metadata_is_extracted(self) -> None:
        """OpenAI 系の usage_metadata を共通キーへ変換する"""
        message = SimpleNamespace(
            response_metadata={},
            additional_kwargs={},
            usage_metadata={
                "input_tokens": 12,
                "output_tokens": 5,
                "input_token_details": {"cache_read": 7},
            },
        )

        metrics = extract_metrics(message)

        self.assertEqual(metrics["prompt_tokens"], 12)
        self.assertEqual(metrics["cached_tokens"], 7)
        self.assertEqual(metrics["eval_tokens"], 5)
        self.assertFalse(metrics["output_incomplete"])

    def test_incomplete_response_is_exposed_without_provider_details(self) -> None:
        """出力上限による不完全応答をUI向けの限定情報として識別する"""
        message = SimpleNamespace(
            response_metadata={
                "status": "incomplete",
                "incomplete_details": {"reason": "max_output_tokens"},
            },
            usage_metadata={"input_tokens": 12, "output_tokens": 20},
        )

        metrics = mark_structured_result(extract_metrics(message), object())

        self.assertTrue(metrics["output_incomplete"])
        self.assertEqual(metrics["incomplete_reason"], "max_output_tokens")
        self.assertFalse(metrics["structured_ok"])

    def test_content_blocks_are_flattened(self) -> None:
        """文字列と text block の両方を表示文字列へ変換する"""
        self.assertEqual(content_to_text([{"type": "text", "text": "A"}, "B"]), "AB")

    def test_failure_metrics_never_include_exception_text(self) -> None:
        """ブラウザとtraceへprovider例外本文を運ばず、成否だけを公開する"""
        structured = mark_structured_result({"prompt_tokens": 3}, None)
        failed = failed_metrics(llm_call_ms=12.0)

        self.assertEqual(structured, {"prompt_tokens": 3, "structured_ok": False})
        self.assertNotIn("parsing_error", failed)

    def test_responses_api_incomplete_status_is_preserved(self) -> None:
        """Responses API直接利用時も不完全理由を正常完了として扱わない"""
        response = SimpleNamespace(
            status="incomplete",
            incomplete_details=SimpleNamespace(reason="max_output_tokens"),
            usage=SimpleNamespace(
                input_tokens=20,
                output_tokens=10,
                input_tokens_details=SimpleNamespace(cached_tokens=4),
            ),
        )

        metrics = extract_responses_metrics(response, 125.0)

        self.assertTrue(metrics["output_incomplete"])
        self.assertFalse(metrics["structured_ok"])
        self.assertEqual(metrics["incomplete_reason"], "max_output_tokens")

    def test_parallel_metrics_aggregate_all_reviewers(self) -> None:
        """Review Panelのtokenと失敗状態を最後の1件だけで代表しない"""
        metrics = aggregate_parallel_metrics([
            {"prompt_tokens": 10, "eval_tokens": 3, "llm_call_ms": 100, "structured_ok": True},
            {"prompt_tokens": 20, "eval_tokens": 4, "llm_call_ms": 150, "structured_ok": False},
        ])

        self.assertEqual(metrics["prompt_tokens"], 30)
        self.assertEqual(metrics["eval_tokens"], 7)
        self.assertEqual(metrics["llm_call_ms"], 150)
        self.assertEqual(metrics["call_count"], 2)
        self.assertFalse(metrics["structured_ok"])


if __name__ == "__main__":
    unittest.main()
