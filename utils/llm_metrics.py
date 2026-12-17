"""OpenAI応答から共通のトークン利用量と表示テキストを抽出する"""

from typing import Any


def _empty() -> dict:
    """メトリクスが取得できない場合のゼロ埋め dict を返す"""
    return {
        "prompt_tokens": 0,
        "cached_tokens": 0,
        "eval_tokens": 0,
        "llm_call_ms": 0.0,
        "response_status": "",
        "incomplete_reason": "",
        "output_incomplete": False,
    }


def extract_metrics(message: Any) -> dict:
    """LangChainのOpenAI応答から利用可能なトークン数を抽出する"""
    if message is None:
        return _empty()
    meta = getattr(message, "response_metadata", None) or {}
    usage = getattr(message, "usage_metadata", None) or {}
    token_usage = meta.get("token_usage", {}) or {}
    input_details = usage.get("input_token_details", {}) or token_usage.get("prompt_tokens_details", {}) or {}
    incomplete_details = meta.get("incomplete_details", {}) or {}
    incomplete_reason = (
        incomplete_details.get("reason", "") if isinstance(incomplete_details, dict) else str(incomplete_details)
    )
    response_status = str(meta.get("status", "") or "")
    # LangChainの版差を吸収するため、正規化済みusageを優先しSDK由来metadataへ退避する
    return {
        "prompt_tokens": usage.get("input_tokens", 0) or token_usage.get("prompt_tokens", 0) or 0,
        "cached_tokens": input_details.get("cache_read", 0) or input_details.get("cached_tokens", 0) or 0,
        "eval_tokens": usage.get("output_tokens", 0) or token_usage.get("completion_tokens", 0) or 0,
        "llm_call_ms": 0.0,
        "response_status": response_status,
        "incomplete_reason": incomplete_reason,
        "output_incomplete": response_status == "incomplete" or bool(incomplete_reason),
    }


def extract_responses_metrics(response: Any, elapsed_ms: float) -> dict:
    """OpenAI Responses APIのstatusとusageを共通メトリクスへ変換する"""
    usage = getattr(response, "usage", None)
    details = getattr(usage, "input_tokens_details", None)
    status = str(getattr(response, "status", "") or "")
    incomplete_details = getattr(response, "incomplete_details", None)
    incomplete_reason = str(getattr(incomplete_details, "reason", "") or "")
    output_incomplete = status == "incomplete" or bool(incomplete_reason)
    return {
        "prompt_tokens": int(getattr(usage, "input_tokens", 0) or 0),
        "cached_tokens": int(getattr(details, "cached_tokens", 0) or 0),
        "eval_tokens": int(getattr(usage, "output_tokens", 0) or 0),
        "llm_call_ms": elapsed_ms,
        "response_status": status,
        "incomplete_reason": incomplete_reason,
        "output_incomplete": output_incomplete,
        "structured_ok": not output_incomplete,
    }


def mark_structured_result(metrics: dict, parsed: object) -> dict:
    """structured output のパース成否をメトリクスへ付加する"""
    result = dict(metrics)
    result["structured_ok"] = parsed is not None and not result.get("output_incomplete", False)
    return result


def failed_metrics(**values: object) -> dict:
    """公開可能な失敗状態だけを持つメトリクスを返す"""
    # 例外本文にはprovider responseや生成内容が含まれ得るため、stateとtraceへ保存しない
    return {**values, "structured_ok": False}


def aggregate_parallel_metrics(values: list[dict]) -> dict:
    """並列LLM呼び出しをtoken合計と最長待ち時間を持つ1件へ集約する"""
    if not values:
        return failed_metrics(call_count=0)
    incomplete_reasons = list(
        dict.fromkeys(str(item.get("incomplete_reason", "")) for item in values if item.get("incomplete_reason"))
    )
    statuses = list(
        dict.fromkeys(str(item.get("response_status", "")) for item in values if item.get("response_status"))
    )
    return {
        "prompt_tokens": sum(int(item.get("prompt_tokens", 0) or 0) for item in values),
        "cached_tokens": sum(int(item.get("cached_tokens", 0) or 0) for item in values),
        "eval_tokens": sum(int(item.get("eval_tokens", 0) or 0) for item in values),
        # 並列処理の体感時間は合計ではなく最も遅い呼び出しに支配される
        "llm_call_ms": max(float(item.get("llm_call_ms", 0.0) or 0.0) for item in values),
        "response_status": ",".join(statuses),
        "incomplete_reason": ",".join(incomplete_reasons),
        "output_incomplete": any(bool(item.get("output_incomplete")) for item in values),
        "structured_ok": all(item.get("structured_ok") is True for item in values),
        "call_count": len(values),
        "structured_failures": sum(item.get("structured_ok") is False for item in values),
        "incomplete_outputs": sum(bool(item.get("output_incomplete")) for item in values),
    }


def content_to_text(content: object) -> str:
    """LangChain の文字列または content block 群から表示用テキストを取り出す"""
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""

    parts = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and isinstance(block.get("text"), str):
            parts.append(block["text"])
    return "".join(parts)
