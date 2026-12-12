"""SIMPLIFY (advice only): passages that are hard to read for the attention / dyslexia persona.

The agent never changes text in the code: wording is the product owner's decision, and a shorter text
can lose a legal or functional meaning. It only writes advice in the report: what it measured
(sentence length, number of actions on the page) and, when an LLM is available, a proposed plainer
wording that must keep every piece of information. Without an LLM, the advice has the measures only.
"""
from __future__ import annotations

import asyncio
from typing import Any

from pydantic import BaseModel, Field

from . import llm
from .harness import BudgetExceeded, Log, budget

log = Log("simplifier")
MAX_PER_PAGE = 3
ACTIONS_LIMIT = 12   # interactive elements in the main content before we suggest grouping


class Rewrite(BaseModel):
    simpler: str = Field(min_length=10, max_length=900)
    keeps_all_information: bool
    keeps_all_actions: bool
    note: str = Field(default="", max_length=240)


SYSTEM = """You help make web text easier to read for people with dyslexia or attention difficulties
(plain language, "Facile à lire et à comprendre"). Rewrite the passage in the SAME language as the input.
Rules: short sentences (15 words at most), common words, active voice, one idea per sentence.
Keep EVERY piece of information, every condition, every legal consequence and every action the reader
must take. Do not add information. If you cannot simplify without losing information, return the original
text and set keeps_all_information to false. Answer in JSON only."""


def _measure_advice(p: dict[str, Any]) -> str:
    return (f"phrase la plus longue : {p['longest_sentence']} mots ({p['sentences']} phrase(s), {p['words']} mots en tout). "
            "Visez 15 mots par phrase au plus, une idée par phrase.")


async def _one(page_id: str, p: dict[str, Any], use_llm: bool, b) -> dict[str, Any]:
    s = {"page": page_id, "data_src": p.get("data_src"), "original": p["text"], "measure": _measure_advice(p),
         "proposal": None, "status": "measure_only"}
    if not use_llm:
        return s
    try:
        r = await llm.ask_json(Rewrite, SYSTEM, [{"type": "text", "text": p["text"]}], b, log, max_tokens=4000, tier="cheap")
    except (llm.LLMFailed, BudgetExceeded) as e:
        s["status"] = "llm_failed"
        s["reason"] = str(e)[:160]
        return s
    if r.keeps_all_information and r.keeps_all_actions and r.simpler.strip() != p["text"].strip():
        s.update(proposal=r.simpler.strip(), status="proposed", note=r.note)
    else:
        s.update(status="kept_original", note=r.note or "L'IA n'a pas trouvé de version plus simple sans perdre d'information.")
    return s


async def simplify(scan: dict[str, Any], use_llm: bool) -> dict[str, Any]:
    b = budget("simplifier")
    use_llm = use_llm and llm.enabled()
    jobs, pages_note = [], []
    for page in scan.get("pages", []):
        plain = page.get("plain") or {}
        passages = sorted(plain.get("passages", []), key=lambda x: -x["longest_sentence"])[:MAX_PER_PAGE]
        jobs += [_one(page["id"], p, use_llm, b) for p in passages]
        if plain.get("actions", 0) > ACTIONS_LIMIT:
            pages_note.append({"page": page["id"], "actions": plain["actions"],
                               "advice": f"{plain['actions']} éléments interactifs dans le contenu principal : "
                                         "regroupez les actions secondaires (menu « Plus », étapes) pour garder une seule action principale visible. "
                                         "Ne supprimez aucune fonction."})
    suggestions = list(await asyncio.gather(*jobs))
    log("done", suggestions=len(suggestions), proposed=sum(s["status"] == "proposed" for s in suggestions), pages=len(pages_note))
    return {"status": "ok", "llm": use_llm, "suggestions": suggestions, "pages": pages_note}


def report_lines(res: dict[str, Any] | None) -> list[str]:
    """Markdown for the PR report. Advice only: nothing here was changed in the code."""
    if not res or (not res.get("suggestions") and not res.get("pages")):
        return []
    L = ["### 💡 Suggestions de simplification (persona attention / dyslexie)", "",
         "> Conseil seulement : l'agent **ne modifie pas** vos textes. Le choix des mots vous appartient, "
         "et une phrase raccourcie peut perdre un sens juridique. Relisez chaque proposition.", ""]
    for s in res.get("suggestions", []):
        where = f"`{s['data_src']}`" if s.get("data_src") else f"page `{s['page']}`"
        L += [f"**Je pense qu'on peut simplifier ce passage** ({where}) : {s['measure']}", "",
              "> " + s["original"].replace("\n", " "), ""]
        if s["status"] == "proposed":
            L += ["Proposition (rédigée par l'IA, toutes les informations conservées selon elle, à vérifier) :", "",
                  "> " + s["proposal"].replace("\n", " "), ""]
        elif s["status"] == "kept_original":
            L += [f"_Pas de proposition : {s.get('note', '')}_", ""]
        elif s["status"] == "llm_failed":
            L += [f"_Proposition non générée (IA indisponible : {s.get('reason', '')})._", ""]
        else:
            L += ["_Proposition de texte : non générée (pas de clé IA ou plan gratuit). Mesures seulement._", ""]
    for p in res.get("pages", []):
        L += [f"**Je pense qu'on peut alléger la page `{p['page']}`** : {p['advice']}", ""]
    return L
