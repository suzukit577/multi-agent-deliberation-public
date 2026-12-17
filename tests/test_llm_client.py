"""LLM provider factory の構成テスト"""

import os
import unittest
from typing import Any
from unittest.mock import patch

from langchain_core.messages import HumanMessage

from agents.facilitator import DecisionBriefOutput
from llm.openai_client import get_chat_model, setup_error
from settings import settings


class LLMClientTest(unittest.TestCase):
    """APIを呼ばずOpenAI clientの安全な初期化だけを検証する"""

    def test_openai_requires_api_key(self) -> None:
        """OpenAI 選択時に認証設定漏れを事前検知する"""
        with patch.dict(os.environ, {}, clear=True):
            self.assertIn("OPENAI_API_KEY", setup_error())

    def test_openai_model_uses_responses_api(self) -> None:
        """OpenAI adapter が Responses API と指定した token 上限を使う"""
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test"}),  # pragma: allowlist secret
            patch.object(settings, "openai_store_responses", False),
        ):
            model: Any = get_chat_model("test-model", 0.0, 123, "low")

        self.assertEqual(model.model_name, "test-model")
        # ChatOpenAIは入力名max_completion_tokensを内部属性max_tokensへ正規化する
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
        """推論なしを選んだ場合だけエージェント別temperatureをAPIへ渡す"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}):  # pragma: allowlist secret
            model: Any = get_chat_model("test-model", 0.4, 123, "none")

        self.assertEqual(model.reasoning_effort, "none")
        self.assertEqual(model.temperature, 0.4)

    def test_astra_uses_supported_reasoning_floor(self) -> None:
        """Astraで未対応のnone指定はlowへ補正する"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}):  # pragma: allowlist secret
            model: Any = get_chat_model("gpt-6-astra", 0.4, 123, "none")

        self.assertEqual(model.reasoning_effort, "low")
        self.assertIsNone(model.temperature)


if __name__ == "__main__":
    unittest.main()
