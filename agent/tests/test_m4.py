"""M4: personas walk the planted app and get blocked for the right reasons; the auditor's LLM output is
strictly validated; the statement draft and voice preview never claim conformance."""
import asyncio
import json
import re

import pytest
from mock_anthropic import serve

from a11y_agent import REPORTS, ROOT
from a11y_agent.auditor import audit_pages
from a11y_agent.locator import locate
from a11y_agent.reporter import voice_preview
from a11y_agent.statement import statement
from a11y_agent.verifier import _port_open
from a11y_agent.walker import walk_all

CONFIG = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))
BASE = CONFIG["base_url"]   # the preview `make test` already serves (Vite locks one preview per app dir)
FORBIDDEN = re.compile(r"\b(compliant|conforme|certifi|100 ?%)", re.I)


@pytest.fixture(scope="module")
def server():
    if not _port_open(int(BASE.rsplit(":", 1)[1].strip("/"))):
        pytest.skip("run through `make test`: it serves the demo app on :4173")


@pytest.fixture(scope="module")
def walks(server):
    cfg = dict(CONFIG, walker=dict(CONFIG["walker"], driver="scripted"))
    return {(w["page"], w["persona"]): w for w in asyncio.run(walk_all(cfg, BASE))}


def rules(w):
    return {f["rule"] for f in w["findings"]}


def test_all_eight_walks_blocked_on_planted_app(walks):
    assert len(walks) == 8   # 2 pages × 4 personas
    assert not any(w["success"] for w in walks.values())


def test_blind_hears_nameless_fields(walks):
    assert "name-missing" in rules(walks[("inscription", "blind")])
    assert "name-missing" in rules(walks[("facture", "blind")])


def test_keyboard_user_cannot_reach_div_button(walks):
    assert "clickable-not-focusable" in rules(walks[("inscription", "keyboard")])


def test_keyboard_trap_in_modal(walks):
    assert "keyboard-trap" in rules(walks[("facture", "keyboard")])


def test_low_vision_runs_at_320px(walks):
    w = walks[("inscription", "low_vision")]
    assert w["steps"] > 0 and w["findings"]


def test_auditor_validates_llm_json(server, monkeypatch):
    scan = json.loads((REPORTS / "scan.json").read_text(encoding="utf-8"))
    bad = {"findings": [{"check": "alt-quality", "rule": "made-up", "wcag": ["1.1.1"], "impact": "serious", "message": "x"}]}
    good = {"findings": [{"check": "rtl-focus-order", "rule": "rtl-focus-order", "wcag": ["2.4.3"], "impact": "moderate",
                          "data_src": "src/pages/Facture.tsx:33", "message": "L'ordre de tabulation va de gauche à droite."}]}
    srv, url, calls = serve(lambda body, n: json.dumps(bad) if n % 2 == 1 else json.dumps(good))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("A11Y_LLM_BASE_URL", url)
    cfg = dict(CONFIG, pages=[p for p in CONFIG["pages"] if p["id"] == "facture"])
    scan = dict(scan, pages=[p for p in scan["pages"] if p["id"] == "facture"])
    out = asyncio.run(audit_pages(scan, cfg, BASE))
    srv.shutdown()
    assert out["status"] == "ok"
    assert [f["rule"] for f in out["findings"]] == ["rtl-focus-order"]   # invalid rule rejected, retry accepted
    assert len(calls) == 2


def test_auditor_not_run_without_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = asyncio.run(audit_pages({"pages": []}, CONFIG))
    assert out["status"] == "not_run"


def test_statement_never_claims_conformance(walks):
    scan = json.loads((REPORTS / "scan.json").read_text(encoding="utf-8"))
    scan = dict(scan, walks=list(walks.values()))
    md = statement(scan, scan, locate(scan, CONFIG), {"units": []}, None)
    assert "Non déterminé" in md
    assert "Non évalué" in md
    text = md.replace("n'atteste pas la conformité", "")
    assert not FORBIDDEN.search(text), FORBIDDEN.search(text)


def test_voice_preview_uses_page_language(walks):
    scan = json.loads((REPORTS / "scan.json").read_text(encoding="utf-8"))
    scan = dict(scan, walks=list(walks.values()))
    html = voice_preview(scan, scan)
    data = json.loads(re.search(r"const D=(\{.*?\});\n", html, re.S).group(1))
    assert data["facture"]["lang"] == "ar" or data["facture"]["lang"].startswith("ar")
    assert data["inscription"]["before"]


def test_report_says_when_auditor_did_not_run(tmp_path):
    from a11y_agent.reporter import pr_body
    ver = {"units": [], "duration_s": 0, "evaluations": 0}
    failed = pr_body({"pages": [], "audit": {"status": "failed", "reason": "replay: no recorded answer"}}, ver, [], log_path=tmp_path / "x")
    assert "Auditeur vision" in failed and "replay: no recorded answer" in failed
    ok = pr_body({"pages": [], "audit": {"status": "ok", "findings": []}}, ver, [], log_path=tmp_path / "x")
    assert "Auditeur vision" not in ok


def test_goal_only_task_uses_ai_or_is_skipped(monkeypatch):
    import pytest

    from a11y_agent import llm
    from a11y_agent.walker import page_driver
    goal_only = {"goal": "Payer la facture", "success_text": "Payé"}
    monkeypatch.setattr(llm, "enabled", lambda: True)
    assert page_driver(goal_only, "scripted") == "llm"
    assert page_driver({**goal_only, "steps": [{"do": "press"}]}, "scripted") == "scripted"
    monkeypatch.setattr(llm, "enabled", lambda: False)
    assert page_driver(goal_only, "scripted") is None
    with pytest.raises(ValueError):
        page_driver({"goal": "x"}, "scripted")


def test_attention_persona_counts_distractions(walks):
    kinds = {d["rule"] for d in walks[("inscription", "attention")]["distractions"]}
    assert {"motion-ignores-reduce", "text-justified", "line-height-tight"} <= kinds


def test_unknown_persona_is_skipped_not_a_crash():
    from a11y_agent.walker import known_personas
    assert known_personas(["blind", "not-a-persona", "keyboard"]) == ["blind", "keyboard"]
