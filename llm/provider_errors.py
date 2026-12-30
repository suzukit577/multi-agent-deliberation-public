"""Classify provider errors that must bypass fallback handling."""

from openai import (
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
)

from llm.openai_client import OpenAIConfigurationError

_FATAL_PROVIDER_ERRORS = (
    OpenAIConfigurationError,
    AuthenticationError,
    PermissionDeniedError,
    NotFoundError,
    BadRequestError,
    UnprocessableEntityError,
    RateLimitError,
)


def raise_for_fatal_provider_error(error: Exception) -> None:
    """Reraise fatal provider errors and leave other fallback decisions to the caller."""
    # Fail the run if authentication, configuration or quota errors persist after SDK retries.
    if isinstance(error, _FATAL_PROVIDER_ERRORS):
        raise error
