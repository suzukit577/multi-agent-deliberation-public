"""fallbackへ変換してはいけないOpenAI provider errorを分類する"""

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
    """回復不能なprovider errorを再送出し、それ以外はcallerのfallback判断へ戻す"""
    # SDK内の再試行後も残る認証・設定・quota問題は、成果物を完成扱いせずrunを失敗させる
    if isinstance(error, _FATAL_PROVIDER_ERRORS):
        raise error
