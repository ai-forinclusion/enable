"""Claude upgrades: model tiers, prompt caching, the per-run cost cap, structural renames, Amira's story."""
import asyncio
import json

import pytest
from mock_anthropic import serve
from pydantic import BaseModel

from a11y_agent import llm
from a11y_agent.guardrails import check
from a11y_agent.harness import Budget, Log
from a11y_agent.narrator import Story, honest, narrate, report_lines, template

F = "demo-app/src/pages/X.tsx"
PAGE = '''export default function X() {
  return (
    <div className="page">
      <h1>Inscription</h1>
      <h4>Vos informations</h4>
      <div className="btn" onClick={() => null}>Valider</div>
    </div>
  )
}
'''


class Ping(BaseModel):
    ok: bool


@pytest.fixture
def claude(monkeypatch):
    def use(responder):
        srv, url, calls = serve(responder)
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
        monkeypatch.setenv("A11Y_LLM_BASE_URL", url)
        monkeypatch.setitem(llm.SPENT, "usd", 0.0)
        return calls
    return use


def ask(tier="smart"):
    return asyncio.run(llm.ask_json(Ping, "sys", [{"type": "text", "text": "hi"}], Budget("t", 30, 10_000, 2), Log("test"), tier=tier))


def test_tiers_pick_haiku_and_sonnet_and_cache_the_system_prompt(claude):
    calls = claude(lambda body, n: '{"ok": true}')
    ask("cheap"), ask("smart")
    assert [c["model"] for c in calls] == ["claude-haiku-5-5", "claude-sonnet-5-5"]
    assert calls[0]["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert calls[0]["thinking"] == {"type": "disabled"} and calls[1]["thinking"] == {"type": "between_tools"}
    assert llm.SPENT["usd"] > 0


def test_cost_cap_stops_live_calls(claude, monkeypatch):
    calls = claude(lambda body, n: '{"ok": true}')
    monkeypatch.setenv("A11Y_MAX_USD", "0.0001")
    monkeypatch.setitem(llm.SPENT, "usd", 0.0002)
    with pytest.raises(llm.LLMFailed, match="cost cap"):
        ask()
    assert calls == [], "no request is sent once the cap is reached"


def test_price_math():
    assert llm.cost("claude-haiku-5-5", 1_000_000, 0) == pytest.approx(0.10)
    assert llm.cost("claude-sonnet-5-5", 0, 1_000_000) == pytest.approx(10.0)


@pytest.mark.parametrize("old,new", [
    ('<div className="page">', '<main className="page">'),
    ('<h4>Vos informations</h4>', '<h2>Vos informations</h2>'),
])
def test_structural_renames_pass(old, new):
    after = PAGE.replace(old, new, 1)
    if old.startswith("<div"):
        after = after.replace("    </div>\n  )", "    </main>\n  )")
    assert check(F, PAGE, after)["ok"], check(F, PAGE, after)


def test_clickable_div_cannot_become_a_landmark():
    after = PAGE.replace('<div className="btn" onClick={() => null}>Valider</div>', '<nav className="btn" onClick={() => null}>Valider</nav>')
    assert not check(F, PAGE, after)["ok"]


def test_two_mains_rejected():
    src = PAGE.replace('<h1>Inscription</h1>', '<main><h1>Inscription</h1></main>')
    after = src.replace('<div className="page">', '<main className="page">').replace("    </div>\n  )", "    </main>\n  )")
    assert not check(F, src, after)["ok"]


WALK_B = {"page": "inscription", "persona": "blind", "success": False, "announced": False, "steps": 5, "error": None,
          "findings": [{"message": "« Numéro de CIN » n'a pas de nom."}], "spoken": ['textbox "Nom"', "textbox"]}
WALK_A = {**WALK_B, "success": True, "announced": True, "steps": 7, "findings": []}


def test_template_tells_the_measured_facts_without_llm():
    out = asyncio.run(narrate({"walks": [WALK_B]}, {"walks": [WALK_A]}, use_llm=False))
    s = out["inscription"]
    assert s["source"] == "template" and "7 touches" in s["fr"] and "Numéro de CIN" in s["fr"] and s["derja"]
    assert "Amira" in "\n".join(report_lines(out))


def test_llm_story_with_invented_number_is_refused(claude):
    claude(lambda body, n: json.dumps({"fr": "J'ai fini en 3 touches, le site est conforme.", "derja": "كمّلت"}))
    out = asyncio.run(narrate({"walks": [WALK_B]}, {"walks": [WALK_A]}, use_llm=True))
    assert out["inscription"]["source"] == "template"


def test_llm_story_kept_when_faithful(claude):
    claude(lambda body, n: json.dumps({"fr": "Avant, le champ CIN restait muet. Après, j'ai fini en 7 touches.",
                                       "derja": "قبل الخانة ما تتكلمش. توّا كمّلت في 7 ضغطات."}))
    out = asyncio.run(narrate({"walks": [WALK_B]}, {"walks": [WALK_A]}, use_llm=True))
    assert out["inscription"]["source"] == "llm"


def test_honesty_check():
    f = {"before": {"keys_pressed": 5}}
    assert honest(Story(fr="5 touches", derja="ok"), f) and not honest(Story(fr="certifié", derja=""), f)
    assert template({"page": "p", "before": None, "after": None}).fr == ""


def test_bad_key_becomes_llm_failed(monkeypatch):
    srv, url, calls = serve(lambda body, n: "{}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "bad")
    monkeypatch.setenv("A11Y_LLM_BASE_URL", "http://127.0.0.1:9")   # nothing listens: connection error
    monkeypatch.setitem(llm.SPENT, "usd", 0.0)
    with pytest.raises(llm.LLMFailed, match="anthropic"):
        ask()
