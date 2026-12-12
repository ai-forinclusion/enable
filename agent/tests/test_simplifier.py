"""Simplifier: advice only, never a code change; measures without an LLM, a checked proposal with one."""
import asyncio

from a11y_agent import llm, simplifier
from a11y_agent.simplifier import Rewrite, report_lines, simplify

LONG = ("Conformément aux dispositions réglementaires en vigueur relatives à l'organisation des études universitaires, "
        "toute inscription dont les informations s'avéreraient inexactes ou incomplètes après vérification par les services "
        "compétents de l'établissement sera considérée comme nulle et non avenue.")


def scan(actions=5):
    return {"pages": [{"id": "inscription", "plain": {"actions": actions, "passages": [
        {"data_src": "src/pages/Inscription.tsx:49", "text": LONG, "words": 40, "sentences": 1, "longest_sentence": 40}]}}]}


def test_measure_only_without_llm(monkeypatch):
    monkeypatch.setattr(llm, "enabled", lambda: False)
    res = asyncio.run(simplify(scan(), use_llm=True))
    s = res["suggestions"][0]
    assert s["status"] == "measure_only" and s["proposal"] is None and "40 mots" in s["measure"]
    md = "\n".join(report_lines(res))
    assert "Je pense qu'on peut simplifier" in md and "ne modifie pas" in md and "non générée" in md


def test_proposal_kept_only_if_information_kept(monkeypatch):
    monkeypatch.setattr(llm, "enabled", lambda: True)
    answers = iter([Rewrite(simpler="Vos informations doivent être exactes. Sinon, l'université annule votre inscription.",
                            keeps_all_information=True, keeps_all_actions=True)])

    async def fake(schema, system, content, b, log, max_tokens=0, **kw):
        return next(answers)
    monkeypatch.setattr(simplifier.llm, "ask_json", fake)
    res = asyncio.run(simplify(scan(), use_llm=True))
    assert res["suggestions"][0]["status"] == "proposed"
    assert "Proposition" in "\n".join(report_lines(res))

    answers = iter([Rewrite(simpler="Soyez honnête.", keeps_all_information=False, keeps_all_actions=True)])
    res = asyncio.run(simplify(scan(), use_llm=True))
    assert res["suggestions"][0]["status"] == "kept_original" and res["suggestions"][0]["proposal"] is None


def test_free_plan_gets_measures_and_busy_page_advice(monkeypatch):
    monkeypatch.setattr(llm, "enabled", lambda: True)
    res = asyncio.run(simplify(scan(actions=30), use_llm=False))
    assert res["suggestions"][0]["status"] == "measure_only"
    assert res["pages"][0]["actions"] == 30 and "Ne supprimez aucune fonction" in res["pages"][0]["advice"]


def test_report_never_claims_compliance():
    md = "\n".join(report_lines({"suggestions": [], "pages": [{"page": "p", "actions": 20, "advice": "x"}]})).lower()
    assert not any(w in md for w in ("conforme", "compliant", "100%", "certifi"))
