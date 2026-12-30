"""Share OpenAI calls and normalization helpers across agents with structured output."""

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
    """Call the model with a schema and return the parsed result and common metrics."""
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
    # Some adapters omit incomplete_details. Treat an unparseable response at the token cap as incomplete.
    if parsed is None and max_output_tokens and metrics["eval_tokens"] >= max_output_tokens:
        metrics["response_status"] = metrics["response_status"] or "incomplete"
        metrics["incomplete_reason"] = metrics["incomplete_reason"] or "max_output_tokens"
        metrics["output_incomplete"] = True
    if metrics["output_incomplete"]:
        parsed = None
    return parsed, mark_structured_result(metrics, parsed)
