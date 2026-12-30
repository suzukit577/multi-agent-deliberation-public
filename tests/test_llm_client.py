"""Test configuration of the model client factory."""

import os
import unittest
from typing import Any
from unittest.mock import patch

from langchain_core.messages import HumanMessage

from agents.facilitator import DecisionBriefOutput
from llm.openai_client import get_chat_model, setup_error
from settings import settings


class LLMClientTest(unittest.TestCase):
    """Check OpenAI client initialization without API calls."""

    def test_openai_requires_api_key(self) -> None:
        """Detect missing credentials before using OpenAI."""
        with patch.dict(os.environ, {}, clear=True):
            self.assertIn("OPENAI_API_KEY", setup_error())

    def test_openai_model_uses_responses_api(self) -> None:
        """Use the Responses API and the requested token limit in the OpenAI adapter."""
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test"}),  # pragma: allowlist secret
            patch.object(settings, "openai_store_responses", False),
        ):
            model: Any = get_chat_model("test-model", 0.0, 123, "low")

        self.assertEqual(model.model_name, "test-model")
        # ChatOpenAI maps the max_completion_tokens argument to its max_tokens attribute.
        self.assertEqual(model.max_tokens, 123)
        self.assertEqual(model.reasoning_effort, "low")
        self.assertEqual(model.verbosity, "medium")
        self.assertIsNone(model.temperature)
        self.assertFalse(model.store)
        self.assertTrue(model.use_responses_api)
        self.assertEqual(model.truncation, "disabled")
        self.assertIsNotNone(model.with_structured_output(DecisionBriefOutput, include_raw=True))

        payload = model._get_request_payload([HumanMessage(content="test")])
        self.assertEqual(payload["max_output_tokens"], 123)
        self.assertEqual(payload["reasoning"], {"effort": "low"})
        self.assertEqual(payload["text"], {"verbosity": "medium"})

    def test_openai_without_reasoning_keeps_agent_temperature(self) -> None:
        """Send role-specific temperatures only when reasoning is off."""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}):  # pragma: allowlist secret
            model: Any = get_chat_model("test-model", 0.4, 123, "none")

        self.assertEqual(model.reasoning_effort, "none")
        self.assertEqual(model.temperature, 0.4)

    def test_astra_uses_supported_reasoning_floor(self) -> None:
        """Map unsupported reasoning effort none to low for Astra."""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}):  # pragma: allowlist secret
            model: Any = get_chat_model("gpt-6-astra", 0.4, 123, "none")

        self.assertEqual(model.reasoning_effort, "low")
        self.assertIsNone(model.temperature)


if __name__ == "__main__":
    unittest.main()
