"""One door to the LLM. Every call returns a pydantic-validated object or raises LLMFailed.

Provider: Anthropic (ANTHROPIC_API_KEY, Anthropic SDK) or Gemini (GEMINI_API_KEY, REST); Anthropic wins
if both are set. Model from A11Y_MODEL. Invalid JSON / schema → retry once with the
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
GEMINI_DEFAULT = "gemini-3.6-flash"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class LLMFailed(RuntimeError):
    pass


_SEMS: dict[int, Any] = {}
RETRY_STATUS = {429, 500, 503}


def _sem():
    """At most A11Y_LLM_CONCURRENCY calls in flight (free tiers rate-limit hard)."""
    import asyncio
    loop = id(asyncio.get_running_loop())   # one semaphore per event loop (each asyncio.run makes a new one)
    if loop not in _SEMS:
        _SEMS[loop] = asyncio.Semaphore(int(os.environ.get("A11Y_LLM_CONCURRENCY", "2")))
    return _SEMS[loop]


def provider() -> str | None:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("GEMINI_API_KEY"):
        return "gemini"
    return None


def enabled() -> bool:
    return provider() is not None


def model() -> str:
    m = os.environ.get("A11Y_MODEL")
    if provider() == "gemini":
        return m if m and m.startswith("gemini") else GEMINI_DEFAULT
    return m or DEFAULT_MODEL


async def _gemini(sys: str, messages: list[dict[str, Any]], max_tokens: int) -> tuple[str, int]:
    """Same content blocks as the Anthropic call (text + base64 images), sent to Gemini's REST API."""
    import asyncio
    import urllib.request

    def parts(c: Any) -> list[dict[str, Any]]:
        if isinstance(c, str):
            return [{"text": c}]
        out = []
        for b in c:
            if b["type"] == "text":
                out.append({"text": b["text"]})
            elif b["type"] == "image":
                out.append({"inline_data": {"mime_type": b["source"]["media_type"], "data": b["source"]["data"]}})
        return out
    body = {"system_instruction": {"parts": [{"text": sys}]},
            "contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": parts(m["content"])} for m in messages],
            "generationConfig": {"maxOutputTokens": max_tokens, "responseMimeType": "application/json"}}
    base = os.environ.get("A11Y_LLM_BASE_URL")
    url = (base.rstrip("/") + "/models/{model}:generateContent" if base else GEMINI_URL).format(model=model())
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})

    def call() -> dict[str, Any]:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    import urllib.error
    for wait in (2, 5, 10, 20, None):   # back off on rate limits / overload, then give up
        try:
            async with _sem():
                data = await asyncio.to_thread(call)
            break
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUS or wait is None:
                raise
            ra = e.headers.get("retry-after")
            await asyncio.sleep(float(ra) if ra and ra.isdigit() else wait)
    cand = (data.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
    return text, int(data.get("usageMetadata", {}).get("totalTokenCount", 0))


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
        raise LLMFailed("no ANTHROPIC_API_KEY or GEMINI_API_KEY")
    client = _client() if provider() == "anthropic" else None
    messages: list[dict[str, Any]] = [{"role": "user", "content": content}]
    schema_hint = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    sys = f"{system}\n\nAnswer with ONE JSON object only, matching this JSON Schema:\n{schema_hint}"
    last_err = ""
    for attempt in (1, 2):
        budget.check()
        if client is not None:
            r = await client.messages.create(model=model(), max_tokens=max_tokens, system=sys, messages=messages)
            tokens = r.usage.input_tokens + r.usage.output_tokens
            text = "".join(getattr(b, "text", "") for b in r.content)
        else:
            try:
                text, tokens = await _gemini(sys, messages, max_tokens)
            except Exception as e:   # HTTP / network errors: the caller marks the item failed
                raise LLMFailed(f"gemini: {type(e).__name__}: {str(e)[:200]}") from e
        budget.spend_tokens(tokens)
        try:
            out = schema.model_validate_json(_extract_json(text))
            log("llm_ok", schema=schema.__name__, attempt=attempt, tokens=tokens, provider=provider(), model=model())
            return out
        except (ValidationError, ValueError) as e:
            last_err = str(e)[:800]
            log("llm_invalid", schema=schema.__name__, attempt=attempt, error=last_err)
            messages += [{"role": "assistant", "content": text},
                         {"role": "user", "content": f"Your answer was invalid: {last_err}\nReturn the corrected JSON object only."}]
    raise LLMFailed(f"invalid output twice: {last_err}")
