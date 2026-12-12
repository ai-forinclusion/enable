"""One door to the LLM. Every call returns a pydantic-validated object or raises LLMFailed.

Model from A11Y_MODEL, key from ANTHROPIC_API_KEY. Invalid JSON / schema → retry once with the
exact validation error → LLMFailed. Token usage is charged to the caller's Budget.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from .harness import Budget, Log

T = TypeVar("T", bound=BaseModel)
DEFAULT_MODEL = "claude-sonnet-5-5"


class LLMFailed(RuntimeError):
    pass


def enabled() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def model() -> str:
    return os.environ.get("A11Y_MODEL", DEFAULT_MODEL)


def _client():
    from anthropic import AsyncAnthropic  # optional dependency
    return AsyncAnthropic(base_url=os.environ.get("A11Y_LLM_BASE_URL") or None)


def _extract_json(text: str) -> str:
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        raise ValueError("no JSON object in the answer")
    return m.group(0)


async def ask_json(schema: type[T], system: str, content: list[dict[str, Any]], budget: Budget,
                   log: Log, max_tokens: int = 2000) -> T:
    if not enabled():
        raise LLMFailed("ANTHROPIC_API_KEY is not set")
    client = _client()
    messages: list[dict[str, Any]] = [{"role": "user", "content": content}]
    schema_hint = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    sys = f"{system}\n\nAnswer with ONE JSON object only, matching this JSON Schema:\n{schema_hint}"
    last_err = ""
    for attempt in (1, 2):
        budget.check()
        r = await client.messages.create(model=model(), max_tokens=max_tokens, system=sys, messages=messages)
        budget.spend_tokens(r.usage.input_tokens + r.usage.output_tokens)
        text = "".join(getattr(b, "text", "") for b in r.content)
        try:
            out = schema.model_validate_json(_extract_json(text))
            log("llm_ok", schema=schema.__name__, attempt=attempt, tokens=r.usage.input_tokens + r.usage.output_tokens)
            return out
        except (ValidationError, ValueError) as e:
            last_err = str(e)[:800]
            log("llm_invalid", schema=schema.__name__, attempt=attempt, error=last_err)
            messages += [{"role": "assistant", "content": text},
                         {"role": "user", "content": f"Your answer was invalid: {last_err}\nReturn the corrected JSON object only."}]
    raise LLMFailed(f"invalid output twice: {last_err}")
