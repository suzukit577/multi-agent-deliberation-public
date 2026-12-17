"""構造化エージェントが共有するOpenAI呼び出しと正規化補助を提供する"""

import time

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel

from utils.llm_metrics import extract_metrics, mark_structured_result


def invoke_structured[SchemaT: BaseModel](
    llm,
    schema: type[SchemaT],
    system_prompt: str,
    user_prompt: str,
    config: RunnableConfig | None = None,
) -> tuple[SchemaT | None, dict]:
    """schema付きLLM呼び出しを実行し、parse結果と共通メトリクスを返す"""
    started = time.time()
    chain = llm.with_structured_output(schema, include_raw=True)
    result = chain.invoke(
        [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ],
        config=config,
    )
    metrics = extract_metrics(result.get("raw"))
    metrics["llm_call_ms"] = (time.time() - started) * 1000
    parsed = result.get("parsed")
    max_output_tokens = int(getattr(llm, "max_tokens", 0) or 0)
    # 一部adapterがincomplete_detailsを落としても、上限到達かつparse不能なら同じ失敗として追跡する
    if parsed is None and max_output_tokens and metrics["eval_tokens"] >= max_output_tokens:
        metrics["response_status"] = metrics["response_status"] or "incomplete"
        metrics["incomplete_reason"] = metrics["incomplete_reason"] or "max_output_tokens"
        metrics["output_incomplete"] = True
    if metrics["output_incomplete"]:
        parsed = None
    return parsed, mark_structured_result(metrics, parsed)
