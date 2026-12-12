"""TRIAGE: rank the barriers by how much they stop a person from finishing the task, not by WCAG rule.

Rules give every finding a measured level first (free, reproducible):
  bloquant  a persona walk failed on it (same rule at the same source location, or the walk's blocking finding)
  gênant    critical/serious impact, or a persona met it on the way but still finished
  mineur    everything else
With an LLM (cheap tier: Haiku or Groq) the order inside the list and a one-line "why" in the user's terms
are added; the answer is refused unless it keeps every id exactly once and never lowers a measured
"bloquant". Without an LLM, or when refused, the rule order stands.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

from . import llm
from .harness import BudgetExceeded, Log, budget
from .models import Finding

log = Log("triage")
LEVELS = ("bloquant", "gênant", "mineur")
Level = Literal["bloquant", "gênant", "mineur"]

SYSTEM = """You rank accessibility barriers by how much each one stops a real person (blind, keyboard-only,
low vision, dyslexic) from finishing the page's task. Measured facts come with each item: which persona walks
failed on it. Never lower an item measured as "bloquant". Keep every id exactly once.
"why": one short sentence in French, in the user's terms (what the person cannot do), no WCAG jargon."""


class Ranked(BaseModel):
    id: str
    level: Level
    why: str


class Triage(BaseModel):
    ranking: list[Ranked]


def _src(f: Finding) -> str | None:
    return f.data_src or (f"{f.file}:{f.line}" if f.file and f.line else None)


def measured(findings: list[Finding], walks: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Level + which personas it touched, from the walks only."""
    out: dict[str, dict[str, Any]] = {}
    for f in findings:
        src = _src(f)
        failed: set[str] = set()
        met: set[str] = set()
        for w in walks:
            if f.pages and w["page"] not in f.pages:
                continue
            # same source line as what the walk tripped on (any rule: an axe "label" and a walk "name-missing" are one
            # barrier), or the same rule when either side has no location
            hit = any((src and x.get("data_src") and src.endswith(x["data_src"]))
                      or (x["rule"] == f.rule and not (src and x.get("data_src")))
                      for x in w.get("findings", []))
            if hit:
                (met if w["success"] else failed).add(w["persona"])
        lvl = "bloquant" if failed else "gênant" if met or f.impact in ("critical", "serious") else "mineur"
        out[f.id] = {"level": lvl, "blocked": sorted(failed), "met": sorted(met)}
    return out


def rule_order(findings: list[Finding], m: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    imp = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}
    fs = sorted(findings, key=lambda f: (LEVELS.index(m[f.id]["level"]), -len(m[f.id]["blocked"]), imp.get(f.impact or "", 4)))
    return [{"id": f.id, "level": m[f.id]["level"], "why": "", "blocked": m[f.id]["blocked"]} for f in fs]


def accept(answer: Triage, findings: list[Finding], m: dict[str, dict[str, Any]]) -> bool:
    ids = [r.id for r in answer.ranking]
    if sorted(ids) != sorted(f.id for f in findings):
        return False
    return all(not (m[r.id]["level"] == "bloquant" and r.level != "bloquant") for r in answer.ranking)


async def triage(findings: list[Finding], walks: list[dict[str, Any]], use_llm: bool) -> dict[str, Any]:
    m = measured(findings, walks)
    ranked, source = rule_order(findings, m), "rules"
    if use_llm and llm.enabled() and findings:
        items = [{"id": f.id, "rule": f.rule, "page": f.pages, "impact": f.impact, "text": (f.help or f.reason or "")[:160],
                  "element": f.element_html[:120], "measured": m[f.id]} for f in findings][:40]
        try:
            a = await llm.ask_json(Triage, SYSTEM, [{"type": "text", "text": str(items)}], budget("triage", None), log,
                                   max_tokens=2500, tier="cheap")
            if accept(a, findings[:40], {k: v for k, v in m.items()}) and len(findings) <= 40:
                ranked = [{"id": r.id, "level": r.level, "why": r.why, "blocked": m[r.id]["blocked"]} for r in a.ranking]
                source = "llm"
            else:
                log("triage_refused", reason="ids changed or a measured blocker was lowered")
        except (llm.LLMFailed, BudgetExceeded) as e:
            log("triage_llm_failed", error=str(e)[:200])
    counts = {lv: sum(r["level"] == lv for r in ranked) for lv in LEVELS}
    return {"source": source, "ranking": ranked, "counts": counts}


PERSONA_FR = {"blind": "aveugle", "keyboard": "clavier", "low_vision": "malvoyant", "attention": "attention"}


def report_lines(t: dict[str, Any] | None, findings: list[Finding], top: int = 8) -> list[str]:
    if not t or not t["ranking"]:
        return []
    fx = {f.id: f for f in findings}
    c = t["counts"]
    L = ["### 🎯 Priorités pour l'utilisateur", "",
         f"**{c['bloquant']} bloquant(s)** · {c['gênant']} gênant(s) · {c['mineur']} mineur(s) — "
         "« bloquant » = un parcours de persona a échoué dessus (mesuré).", "",
         "| # | Niveau | Problème | Où | Pourquoi ça compte |", "|---|---|---|---|---|"]
    for i, r in enumerate(t["ranking"][:top], 1):
        f = fx.get(r["id"])
        if not f:
            continue
        where = f"`{f.file}:{f.line}`" if f.file else "_non localisé_"
        who = f"bloque : {', '.join(PERSONA_FR.get(p, p) for p in r['blocked'])}" if r["blocked"] else ""
        why = r["why"] or who or (f.help or "")[:80]
        L.append(f"| {i} | {r['level']} | `{f.rule}` | {where} | {why.replace('|', '/')} |")
    L += ["", "_Niveaux mesurés par les parcours ; " + ("ordre et explications proposés par l'IA, vérifiés (aucun bloquant déclassé)._"
                                                      if t["source"] == "llm" else "ordre par règles, sans IA._"), ""]
    return L
