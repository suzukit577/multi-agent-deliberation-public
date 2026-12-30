"""Provide OpenAI clients for LangChain and the Responses API."""

import importlib.util
import os
from functools import cache

from langchain_core.language_models.chat_models import BaseChatModel
from openai import OpenAI

from llm.model_config import reasoning_effort_for_model
from settings import settings


class OpenAIConfigurationError(RuntimeError):
    """OpenAI cannot be configured safely."""


def setup_error() -> str:
    """Return a public explanation for missing OpenAI dependencies or API keys."""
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
    """Return a Responses API ChatOpenAI instance for structured agents."""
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
    # Omit unsupported temperature settings during reasoning to avoid request rejection.
    if effort == "none":
        options["temperature"] = temperature
    return ChatOpenAI(**options)


@cache
def get_responses_client() -> OpenAI:
    """Reuse a process-local OpenAI client for hosted tools."""
    if error := setup_error():
        raise OpenAIConfigurationError(error)
    return OpenAI(timeout=settings.openai_timeout, max_retries=settings.openai_max_retries)
