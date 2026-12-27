"""LangChainとResponses APIで共有するOpenAI client factoryを提供する"""

import importlib.util
import os
from functools import cache

from langchain_core.language_models.chat_models import BaseChatModel
from openai import OpenAI

from llm.model_config import reasoning_effort_for_model
from settings import settings


class OpenAIConfigurationError(RuntimeError):
    """OpenAI APIを安全に構成できない場合の例外"""


def setup_error() -> str:
    """OpenAI依存またはAPI keyが不足していれば公開可能な説明を返す"""
    if importlib.util.find_spec("langchain_openai") is None:
        return "Install langchain-openai to use the OpenAI API."
    if not os.getenv("OPENAI_API_KEY"):
        return "Set OPENAI_API_KEY on the server to use the OpenAI API."
    return ""


def get_chat_model(
    model: str,
    temperature: float,
    max_output_tokens: int,
    reasoning_effort: str,
) -> BaseChatModel:
    """構造化エージェント用のResponses API対応ChatOpenAIを返す"""
    if error := setup_error():
        raise OpenAIConfigurationError(error)
    from langchain_openai import ChatOpenAI

    effort = reasoning_effort_for_model(model, reasoning_effort)
    options = {
        "model": model,
        "max_completion_tokens": max_output_tokens,
        "timeout": settings.openai_timeout,
        "max_retries": settings.openai_max_retries,
        "stream_usage": True,
        "reasoning_effort": effort,
        "verbosity": settings.openai_verbosity,
        "store": settings.openai_store_responses,
        "use_responses_api": True,
        "truncation": "disabled",
    }
    # reasoning利用時に未対応のtemperatureを送らず、API request自体の失敗を避ける
    if effort == "none":
        options["temperature"] = temperature
    return ChatOpenAI(**options)


@cache
def get_responses_client() -> OpenAI:
    """Hosted tools用のOpenAI clientをプロセス内で再利用する"""
    if error := setup_error():
        raise OpenAIConfigurationError(error)
    return OpenAI(timeout=settings.openai_timeout, max_retries=settings.openai_max_retries)
