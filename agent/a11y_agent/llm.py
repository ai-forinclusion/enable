"""One door to the LLM. Every call returns a pydantic-validated object or raises LLMFailed.

Provider: Anthropic (ANTHROPIC_API_KEY, Anthropic SDK) wins if set; otherwise Groq (GROQ_API_KEY, free tier) and
Gemini (GEMINI_API_KEY, REST), both used when both keys are set: the critic asks Gemini first and every other role asks
Groq first, so the critic runs on another model than the fixer; a failed call goes to the other one. Model from A11Y_MODEL. Invalid JSON / schema → retry once with the
exact validation error → LLMFailed. Token usage is charged to the caller's Budget.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from .harness import Budget, Log

T = TypeVar("T", bound=BaseModel)
DEFAULT_MODEL = "claude-sonnet-5-5"   # "smart" tier: fixer, critic, auditor (quality matters)
CHEAP_MODEL = "claude-haiku-5-5"      # "cheap" tier: walker steps, simplifier, Amira narration
# USD per million tokens (input, output, cache read), Claude API list prices
PRICES = {"claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-sonnet-5-5": (2.0, 10.0, 0.10),
          "claude-opus-5-5": (4.0, 20.0, 0.20)}
GEMINI_DEFAULT = "gemini-3.6-flash"
GROQ_DEFAULT = "qwen/qwen3.8-27b"     # free tier, sees images, JSON mode (console.groq.com/docs/vision)
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MAX_IMAGES = 3
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class LLMFailed(RuntimeError):
    pass


_SEMS: dict[int, Any] = {}
RETRY_STATUS = {429, 500, 503}


def _waits(quick: bool) -> tuple[int | None, ...]:
    """Back-off before each retry (None = give up). quick: another provider is next, so retry once and move on."""
    return (2, None) if quick else (2, 5, 10, 20, None)


def _sem():
    """At most A11Y_LLM_CONCURRENCY calls in flight (free tiers rate-limit hard)."""
    import asyncio
    loop = id(asyncio.get_running_loop())   # one semaphore per event loop (each asyncio.run makes a new one)
    if loop not in _SEMS:
        _SEMS[loop] = asyncio.Semaphore(int(os.environ.get("A11Y_LLM_CONCURRENCY", "2")))
    return _SEMS[loop]


def providers(role: str = "default") -> list[str]:
    """Providers that have a key, in the order to try them for this role."""
    out = []
    if os.environ.get("ANTHROPIC_API_KEY") and not SPENT.get("dead_key"):
        out.append("anthropic")   # once Claude refuses the key (401), the next provider takes over for this run
    order = ("gemini", "groq") if role == "critic" else ("groq", "gemini")
    return out + [p for p in order if os.environ.get(f"{p.upper()}_API_KEY")]


def provider(role: str = "default") -> str | None:
    """First provider for this role (None without any key)."""
    return next(iter(providers(role)), None)


CACHE_DIR = Path(os.environ.get("A11Y_LLM_CACHE_DIR") or Path(__file__).resolve().parents[2] / ".a11y" / "llm-cache")


USED: dict[str, int] = {}   # source ("gemini", "anthropic", "replay") -> answers used this run
SPENT: dict[str, float] = {"usd": 0.0}       # live API cost of this run; A11Y_MAX_USD caps it (then rules take over)


def max_usd() -> float:
    return float(os.environ.get("A11Y_MAX_USD", "0.40"))


def cost(model_id: str, inp: int, out: int, cache_read: int = 0) -> float:
    pi, po, pc = PRICES.get(model_id, PRICES[DEFAULT_MODEL])
    return (inp * pi + out * po + cache_read * pc) / 1e6


def label() -> str | None:
    """How the AI answers of this run were obtained, for the report."""
    if not USED:
        return model() if provider() else None
    live = [k for k in USED if k != "replay"]
    parts = [f"{model(prov=k)} ({USED[k]} appels {k}, {SPENT['usd']:.3f} $)" if k == "anthropic" else f"{model(prov=k)} ({USED[k]} appels {k})"
             for k in live]
    if USED.get("replay"):
        parts.append(f"{USED['replay']} réponses IA rejouées depuis .a11y/llm-cache (enregistrées lors d'un run précédent)")
    return " · ".join(parts)


def cache_mode() -> str:
    """off | auto (default: replay a recorded answer if there is one, else call and record) | replay (never call)."""
    return os.environ.get("A11Y_LLM_CACHE", "auto")


def enabled() -> bool:
    return provider() is not None or (cache_mode() != "off" and CACHE_DIR.is_dir() and any(CACHE_DIR.glob("*.json")))


def _cache_key(sys: str, messages: list[dict[str, Any]]) -> str:
    """Text parts + image hashes; the provider/model is NOT in the key so a recorded run replays anywhere."""
    def norm(c: Any) -> Any:
        if isinstance(c, str):
            return c
        return [b.get("text") if b.get("type") == "text"
                else hashlib.sha256(b.get("source", {}).get("data", "").encode()).hexdigest()[:16] for b in c]
    blob = json.dumps([sys, [(m["role"], norm(m["content"])) for m in messages]], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:24]


async def _raw(sys: str, messages: list[dict[str, Any]], max_tokens: int, client: Any,
               tier: str = "smart", role: str = "default", log: Log | None = None) -> tuple[str, int, str]:
    """One model call → (text, tokens, source). source is the provider actually used, or "replay"."""
    mode, key = cache_mode(), _cache_key(sys, messages)
    path = CACHE_DIR / f"{key}.json"
    if mode != "off" and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))["text"], 0, "replay"
    if mode == "replay" or not providers(role):
        raise LLMFailed(f"replay: no recorded answer ({key})")
    if client is not None:
        if SPENT["usd"] >= max_usd():
            raise LLMFailed(f"cost cap reached ({SPENT['usd']:.3f} $ >= A11Y_MAX_USD {max_usd()} $): rules only from here")
        source = "anthropic"
        m = model(tier, source)
        # thinking off: these are short structured answers, thinking tokens would be most of the bill
        thinking = {"type": "between_tools"} if m.startswith("claude-sonnet-5-5") else {"type": "disabled"}
        try:
            async with _sem():
                r = await client.messages.create(
                    model=m, max_tokens=max_tokens, messages=messages, thinking=thinking,  # type: ignore[arg-type,unused-ignore]
                    # the system prompt (rules + JSON schema) repeats across calls: cache it
                    system=[{"type": "text", "text": sys, "cache_control": {"type": "ephemeral"}}])
        except Exception as e:   # auth, network, rate limit: the caller falls back to rules
            if "Authentication" in type(e).__name__ or "PermissionDenied" in type(e).__name__:
                SPENT["dead_key"] = 1   # a refused key will not work later in this run: stop asking
            raise LLMFailed(f"anthropic: {type(e).__name__}: {str(e)[:200]}") from e
        u = r.usage
        cr, cw = getattr(u, "cache_read_input_tokens", 0) or 0, getattr(u, "cache_creation_input_tokens", 0) or 0
        SPENT["usd"] += cost(m, u.input_tokens + int(cw * 1.25), u.output_tokens, cr)
        text, tokens = "".join(getattr(b, "text", "") for b in r.content), u.input_tokens + u.output_tokens + cr + cw
    else:
        chain = [p for p in providers(role) if p != "anthropic"]
        errors: list[str] = []
        for i, source in enumerate(chain):
            try:
                text, tokens = await (_groq if source == "groq" else _gemini)(sys, messages, max_tokens,
                                                                                 quick=i + 1 < len(chain))
                break
            except Exception as e:   # HTTP 413/429/5xx, timeout: try the next provider, then the caller falls back to rules
                errors.append(f"{source}: {type(e).__name__}: {str(e)[:200]}")
                if log and i + 1 < len(chain):
                    code = getattr(e, "code", None)
                    reason = f"HTTP {code}" if isinstance(code, int) else (str(e).split("\n")[0][:120] or type(e).__name__)
                    log("llm_fallback", **{"from": source, "to": chain[i + 1], "reason": reason})
        else:
            raise LLMFailed(" | ".join(errors))
    if mode != "off":
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"provider": source, "model": model(tier, source), "text": text}, ensure_ascii=False, indent=1), encoding="utf-8")
    return text, tokens, source


def model(tier: str = "smart", prov: str | None = None) -> str:
    """Model of `prov` (default: the first provider). smart = A11Y_MODEL or Sonnet 5.5; cheap = A11Y_MODEL_CHEAP or
    Haiku 5.5. Gemini and Groq have one model each."""
    m = os.environ.get("A11Y_MODEL")
    p = prov if prov in ("anthropic", "groq", "gemini") else provider()
    if p == "gemini":
        return m if m and m.startswith("gemini") else GEMINI_DEFAULT
    if p == "groq":
        return m if m and not m.startswith(("claude", "gemini")) else GROQ_DEFAULT
    if tier == "cheap":
        return os.environ.get("A11Y_MODEL_CHEAP") or CHEAP_MODEL
    return m or DEFAULT_MODEL


async def _gemini(sys: str, messages: list[dict[str, Any]], max_tokens: int, quick: bool = False) -> tuple[str, int]:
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
            "generationConfig": {"maxOutputTokens": max_tokens + 4096, "responseMimeType": "application/json",
                                 # Gemini's thinking tokens come out of maxOutputTokens: without this the JSON was cut mid-string
                                 "thinkingConfig": {"thinkingLevel": "low"}}}
    base = os.environ.get("A11Y_LLM_BASE_URL")
    url = (base.rstrip("/") + "/models/{model}:generateContent" if base else GEMINI_URL).format(model=model(prov="gemini"))
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})

    def call() -> dict[str, Any]:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    import urllib.error
    for wait in _waits(quick):   # back off on rate limits / overload, then give up
        try:
            async with _sem():
                data = await asyncio.to_thread(call)
            break
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUS or wait is None:
                raise
            ra = e.headers.get("retry-after")
            await asyncio.sleep(float(ra) if ra and ra.isdigit() and not quick else wait)
    cand = (data.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
    return text, int(data.get("usageMetadata", {}).get("totalTokenCount", 0))


async def _post_json(url: str, body: dict[str, Any], headers: dict[str, str], quick: bool = False) -> dict[str, Any]:
    """POST with back-off on rate limits / overload (free tiers), at most A11Y_LLM_CONCURRENCY in flight."""
    import asyncio
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 # Groq sits behind Cloudflare, which refuses Python's default user agent (403, error 1010)
                                 headers={"content-type": "application/json", "user-agent": "a11y-agent/1.0", **headers})

    def call() -> dict[str, Any]:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    for wait in _waits(quick):
        try:
            async with _sem():
                return await asyncio.to_thread(call)
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUS or wait is None:
                detail = e.read()[:300].decode("utf-8", "replace")
                raise LLMFailed(f"HTTP {e.code}: {detail}") from e
            ra = e.headers.get("retry-after")
            await asyncio.sleep(float(ra) if ra and ra.replace(".", "").isdigit() and not quick else wait)
    raise LLMFailed("unreachable")


async def _groq(sys: str, messages: list[dict[str, Any]], max_tokens: int, quick: bool = False) -> tuple[str, int]:
    """Groq's OpenAI-compatible chat API: text + base64 images as data URLs, JSON mode."""
    seen = 0

    def parts(c: Any) -> Any:
        nonlocal seen
        if isinstance(c, str):
            return c
        out = []
        for b in c:
            if b["type"] == "text":
                out.append({"type": "text", "text": b["text"]})
            elif b["type"] == "image" and seen < GROQ_MAX_IMAGES:   # the vision model takes 3 images per request
                seen += 1
                out.append({"type": "image_url", "image_url": {"url": f"data:{b['source']['media_type']};base64,{b['source']['data']}"}})
        return out
    body = {"model": model(prov="groq"), "max_tokens": max_tokens, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": sys}] + [{"role": m["role"], "content": parts(m["content"])} for m in messages]}
    base = os.environ.get("A11Y_LLM_BASE_URL")
    url = base.rstrip("/") + "/chat/completions" if base else GROQ_URL
    data = await _post_json(url, body, {"authorization": f"Bearer {os.environ['GROQ_API_KEY']}"}, quick=quick)
    text = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    return text, int((data.get("usage") or {}).get("total_tokens", 0))


def _client():
    from anthropic import AsyncAnthropic  # optional dependency
    return AsyncAnthropic(base_url=os.environ.get("A11Y_LLM_BASE_URL") or None)


def _extract_json(text: str) -> str:
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        raise ValueError("no JSON object in the answer")
    return m.group(0)


async def ask_json(schema: type[T], system: str, content: list[dict[str, Any]], budget: Budget,
                   log: Log, max_tokens: int = 2000, tier: str = "smart", role: str = "default") -> T:
    if not enabled():
        raise LLMFailed("no ANTHROPIC_API_KEY or GEMINI_API_KEY (or A11Y_LLM_CACHE=replay)")
    client = _client() if provider() == "anthropic" else None
    messages: list[dict[str, Any]] = [{"role": "user", "content": content}]
    schema_hint = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    sys = f"{system}\n\nAnswer with ONE JSON object only, matching this JSON Schema:\n{schema_hint}"
    last_err = ""
    for attempt in (1, 2):
        budget.check()
        text, tokens, source = await _raw(sys, messages, max_tokens, client, tier, role, log)
        USED[source] = USED.get(source, 0) + 1
        budget.spend_tokens(tokens)
        try:
            out = schema.model_validate_json(_extract_json(text))
            log("llm_ok", schema=schema.__name__, attempt=attempt, tokens=tokens, provider=source, model=model(tier, source),
                usd=round(SPENT["usd"], 4))
            return out
        except (ValidationError, ValueError) as e:
            last_err = str(e)[:800]
            log("llm_invalid", schema=schema.__name__, attempt=attempt, error=last_err)
            messages += [{"role": "assistant", "content": text},
                         {"role": "user", "content": f"Your answer was invalid: {last_err}\nReturn the corrected JSON object only."}]
    raise LLMFailed(f"invalid output twice: {last_err}")
