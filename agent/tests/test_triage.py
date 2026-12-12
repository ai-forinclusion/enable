"""Triage: levels come from the walks; the AI may reorder and explain, never drop an id or lower a blocker."""
import asyncio
import json

from mock_anthropic import serve

from a11y_agent import llm
from a11y_agent.models import Finding
from a11y_agent.triage import measured, report_lines, triage

F = [Finding(id="label-1", rule="label", source="axe", impact="critical", pages=["p"], file="app/src/A.tsx", line=36,
             data_src="src/A.tsx:36"),
     Finding(id="alt-1", rule="image-alt", source="axe", impact="critical", pages=["p"], file="app/src/A.tsx", line=21),
     Finding(id="region-1", rule="region", source="axe", impact="moderate", pages=["p"])]
W = [{"page": "p", "persona": "blind", "success": False, "findings": [{"rule": "name-missing", "data_src": "src/A.tsx:36"}]},
     {"page": "p", "persona": "keyboard", "success": True, "findings": []}]


def test_levels_are_measured_from_walks():
    m = measured(F, W)
    assert m["label-1"] == {"level": "bloquant", "blocked": ["blind"], "met": []}
    assert m["alt-1"]["level"] == "gênant" and m["region-1"]["level"] == "mineur"


def test_rules_order_without_llm():
    t = asyncio.run(triage(F, W, use_llm=False))
    assert [r["id"] for r in t["ranking"]] == ["label-1", "alt-1", "region-1"] and t["source"] == "rules"
    assert "bloquant" in "\n".join(report_lines(t, F))


def _claude(monkeypatch, answer):
    srv, url, calls = serve(lambda body, n: json.dumps(answer))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("A11Y_LLM_BASE_URL", url)
    monkeypatch.setitem(llm.SPENT, "usd", 0.0)
    monkeypatch.setitem(llm.SPENT, "dead_key", 0)
    return calls


def test_llm_may_reorder_and_explain(monkeypatch):
    calls = _claude(monkeypatch, {"ranking": [
        {"id": "label-1", "level": "bloquant", "why": "Amira ne sait pas quoi taper dans le champ CIN."},
        {"id": "region-1", "level": "gênant", "why": "Difficile de trouver le contenu principal."},
        {"id": "alt-1", "level": "gênant", "why": "Le logo reste muet."}]})
    t = asyncio.run(triage(F, W, use_llm=True))
    assert t["source"] == "llm" and t["ranking"][1]["id"] == "region-1" and calls[0]["model"] == "claude-haiku-5-5"


def test_llm_cannot_lower_a_measured_blocker_or_drop_ids(monkeypatch):
    _claude(monkeypatch, {"ranking": [{"id": "label-1", "level": "mineur", "why": "x"},
                                      {"id": "alt-1", "level": "gênant", "why": "x"}, {"id": "region-1", "level": "mineur", "why": "x"}]})
    assert asyncio.run(triage(F, W, use_llm=True))["source"] == "rules"
    _claude(monkeypatch, {"ranking": [{"id": "label-1", "level": "bloquant", "why": "x"}]})
    assert asyncio.run(triage(F, W, use_llm=True))["source"] == "rules"
