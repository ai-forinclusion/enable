"""Groq + Gemini together: the critic asks Gemini first, other roles Groq first; a failed call goes to the other."""
import asyncio

import pytest
from pydantic import BaseModel

from a11y_agent import llm
from a11y_agent.harness import Budget, Log


class Out(BaseModel):
    ok: bool


def setup(monkeypatch, tmp_path, keys, fail=()):
    """Fake _groq/_gemini (no network); providers in `fail` raise HTTP 429. Returns the call list and log path."""
    for k in ("ANTHROPIC_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "A11Y_MODEL"):
        monkeypatch.delenv(k, raising=False)
    for k in keys:
        monkeypatch.setenv(f"{k.upper()}_API_KEY", "test")
    calls = []

    def fake(name):
        async def call(sys, messages, max_tokens, quick=False):
            calls.append(name)
            if name in fail:
                raise llm.LLMFailed("HTTP 429: rate limited")
            return '{"ok": true}', 10
        return call
    monkeypatch.setattr(llm, "_groq", fake("groq"))
    monkeypatch.setattr(llm, "_gemini", fake("gemini"))
    return calls, tmp_path / "log.jsonl"


def ask(log_path, role="default"):
    return asyncio.run(llm.ask_json(Out, "sys", [{"type": "text", "text": "q"}], Budget("t", 30, 10_000, 3),
                                    Log("test", log_path), role=role))


def test_critic_gemini_first_fixer_groq_first(monkeypatch, tmp_path):
    calls, log = setup(monkeypatch, tmp_path, ["groq", "gemini"])
    ask(log, role="critic")
    ask(log)
    assert calls == ["gemini", "groq"]
    events = log.read_text(encoding="utf-8")
    assert '"provider": "gemini", "model": "gemini-3.6-flash"' in events
    assert f'"provider": "groq", "model": "{llm.GROQ_DEFAULT}"' in events


def test_groq_429_goes_to_gemini(monkeypatch, tmp_path):
    calls, log = setup(monkeypatch, tmp_path, ["groq", "gemini"], fail={"groq"})
    assert ask(log).ok
    assert calls == ["groq", "gemini"]
    events = log.read_text(encoding="utf-8")
    assert '"event": "llm_fallback", "from": "groq", "to": "gemini", "reason": "HTTP 429: rate limited"' in events
    assert '"provider": "gemini"' in events


def test_both_failing_raises(monkeypatch, tmp_path):
    calls, log = setup(monkeypatch, tmp_path, ["groq", "gemini"], fail={"groq", "gemini"})
    with pytest.raises(llm.LLMFailed) as e:
        ask(log)
    assert calls == ["groq", "gemini"]
    assert str(e.value).startswith("groq:") and "gemini:" in str(e.value)


@pytest.mark.parametrize("key", ["groq", "gemini"])
def test_one_key_unchanged(monkeypatch, tmp_path, key):
    calls, log = setup(monkeypatch, tmp_path, [key], fail={key})
    assert llm.providers("critic") == llm.providers() == [key]
    with pytest.raises(llm.LLMFailed) as e:
        ask(log, role="critic")
    assert calls == [key]
    assert str(e.value) == f"{key}: LLMFailed: HTTP 429: rate limited"
    assert "llm_fallback" not in (log.read_text(encoding="utf-8") if log.exists() else "")


def test_claude_still_first(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path, ["anthropic", "groq", "gemini"])
    assert llm.providers("critic") == ["anthropic", "gemini", "groq"]
    monkeypatch.setitem(llm.SPENT, "dead_key", 1)
    assert llm.providers() == ["groq", "gemini"]


def http_setup(monkeypatch, keys):
    """Fake urlopen (Gemini always 429 with retry-after 30, Groq answers) and an instant asyncio.sleep."""
    import io
    import json
    import urllib.error
    import urllib.request
    for k in ("ANTHROPIC_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "A11Y_MODEL", "A11Y_LLM_BASE_URL"):
        monkeypatch.delenv(k, raising=False)
    for k in keys:
        monkeypatch.setenv(f"{k.upper()}_API_KEY", "test")
    calls, sleeps = [], []

    def urlopen(req, timeout=None):
        if "generateContent" in req.full_url:
            calls.append("gemini")
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {"retry-after": "30"}, io.BytesIO())
        calls.append("groq")
        body = json.dumps({"choices": [{"message": {"content": '{"ok": true}'}}], "usage": {"total_tokens": 5}})
        return io.BytesIO(body.encode())

    async def sleep(s):
        sleeps.append(s)
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(asyncio, "sleep", sleep)
    return calls, sleeps


def test_gemini_429_moves_on_quickly(monkeypatch, tmp_path):
    calls, sleeps = http_setup(monkeypatch, ["groq", "gemini"])
    assert ask(tmp_path / "log.jsonl", role="critic").ok
    assert calls == ["gemini", "gemini", "groq"], "one quick retry, then the other provider"
    assert sleeps == [2], "retry-after is ignored when another provider is next"


def test_one_key_keeps_long_backoff(monkeypatch, tmp_path):
    calls, sleeps = http_setup(monkeypatch, ["gemini"])
    with pytest.raises(llm.LLMFailed):
        ask(tmp_path / "log.jsonl", role="critic")
    assert calls == ["gemini"] * 5 and sleeps == [30.0] * 4, "all retries, honouring retry-after"
