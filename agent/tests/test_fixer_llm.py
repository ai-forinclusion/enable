"""The LLM fixer path, end to end against a mock API: strict JSON, retry once, guardrails, diff."""
import asyncio
import json
import re

import pytest

from a11y_agent import ROOT, REPORTS
from a11y_agent.fixer import fix_file
from a11y_agent.memory import RepoMemory, RunState
from a11y_agent.models import Finding
from mock_anthropic import serve

FILE = "demo-app/src/pages/Inscription.tsx"


def finding(rule, line, html=""):
    return Finding(id=f"{rule}-t", rule=rule, source="axe", wcag=["1.1.1"], file=FILE, line=line, element_html=html, pages=["inscription"])


@pytest.fixture
def env(monkeypatch, tmp_path):
    def use(responder):
        srv, url, calls = serve(responder)
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
        monkeypatch.setenv("A11Y_LLM_BASE_URL", url)
        return calls
    return use


def run(findings, tmp_path):
    return asyncio.run(fix_file(FILE, findings, True, RepoMemory(), RunState(tmp_path / "rs.json")))


def test_llm_edit_kept_after_one_invalid_answer(env, tmp_path):
    good = {"edits": [{"finding_id": "image-alt-t", "line": 21, "old": '<img src="/img/logo.svg" className="logo" />',
                       "new": '<img src="/img/logo.svg" className="logo" alt="Logo de l\'Université El Amal" />',
                       "why": "Le logo identifie l'université."}], "skipped": []}
    calls = env(lambda body, n: "not json at all" if n == 1 else json.dumps(good))
    r = run([finding("image-alt", 21, '<img src="/img/logo.svg" class="logo">')], tmp_path)
    assert r.backend == "rules+llm" and len(calls) == 2, "invalid JSON is retried exactly once"
    assert "invalid" in calls[1]["messages"][-1]["content"]
    assert r.guardrails["final"]["ok"] and 'alt="Logo de l' in r.diff
    assert any("SVG source" in (p.get("text") or "") for p in calls[0]["messages"][0]["content"]), "the model sees the image"


def test_llm_unsafe_edit_is_rejected(env, tmp_path):
    bad = {"edits": [{"finding_id": "image-alt-t", "line": 21, "old": '<img src="/img/logo.svg" className="logo" />',
                      "new": '<img src="/img/logo.svg" className="logo" aria-hidden="true" tabIndex={2} />',
                      "why": "hide it"}], "skipped": []}
    env(lambda body, n: json.dumps(bad))
    r = run([finding("image-alt", 21)], tmp_path)
    assert r.diff == "" and r.guardrails["rejected"][0]["stage"] == "guardrails"
    assert any("tabIndex > 0" in p for p in r.guardrails["rejected"][0]["problems"])


def test_llm_invalid_twice_marks_failed(env, tmp_path):
    env(lambda body, n: '{"edits": "nope"}')
    r = run([finding("image-alt", 21)], tmp_path)
    assert r.diff == "" and "invalid output twice" in (r.error or "")
    assert r.skipped[0]["reason"].startswith("LLM fixer failed")


def test_retry_gets_previous_diff_and_exact_error(env, tmp_path):
    state = RunState(tmp_path / "rs.json")
    state.record("image-alt-t", "--- a/x\n+++ b/x\n-old\n+new", "after: parse error: Unexpected token (21:40)")
    calls = env(lambda body, n: json.dumps({"edits": [], "skipped": [{"finding_id": "image-alt-t", "reason": "unsure"}]}))
    asyncio.run(fix_file(FILE, [finding("image-alt", 21)], True, RepoMemory(), state))
    text = json.dumps(calls[0]["messages"][0]["content"], ensure_ascii=False)
    assert "previous attempt" in text and "Unexpected token (21:40)" in text
