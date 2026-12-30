"""Test common metrics and artifact generation."""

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
    """Normalize usage and content blocks from OpenAI responses."""

    def test_openai_usage_metadata_is_extracted(self) -> None:
        """Map OpenAI usage_metadata to common keys."""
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
        """Expose limited information about incomplete responses at the output cap."""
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
        """Extract display text from strings and text blocks."""
        self.assertEqual(content_to_text([{"type": "text", "text": "A"}, "B"]), "AB")

    def test_failure_metrics_never_include_exception_text(self) -> None:
        """Expose status without copying provider exception text to the browser or trace."""
        structured = mark_structured_result({"prompt_tokens": 3}, None)
        failed = failed_metrics(llm_call_ms=12.0)

        self.assertEqual(structured, {"prompt_tokens": 3, "structured_ok": False})
        self.assertNotIn("parsing_error", failed)

    def test_responses_api_incomplete_status_is_preserved(self) -> None:
        """Detect incomplete responses in direct Responses API calls."""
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
        """Account for all panel calls when reporting tokens and failures."""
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
