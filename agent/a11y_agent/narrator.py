"""Amira's story: the blind persona's walk told in the first person, before and after the fixes.

Facts come from the walker (success, steps, what the screen reader said, where it blocked), never from
the model. With an LLM (cheap tier: Haiku) the facts are retold in French and Tunisian Derja; the
answer is refused if it brings a number that is not in the facts or a compliance word. Without an LLM,
or when the answer is refused, a fixed French + Derja template tells the same facts.
"""
from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel

from . import llm
from .harness import BudgetExceeded, Log, budget

log = Log("narrator")
BANNED = re.compile(r"conforme|compliant|certifi|100\s*%", re.I)

SYSTEM = """You are Amira, a blind student in Tunisia who uses a screen reader and only the keyboard.
Tell, in the first person, what happened when you tried this task on the website, before and after the fix.
Use ONLY the facts given. Do not invent a number, a field or an outcome. 3 short sentences per language at most.
"fr": French. "derja": Tunisian Arabic (Derja) written in Arabic script, the way people speak in Tunis.
Never say the site is compliant, certified or 100% accessible."""


class Story(BaseModel):
    fr: str
    derja: str


def facts(page: str, before: dict[str, Any], after: dict[str, Any] | None) -> dict[str, Any]:
    def one(w: dict[str, Any] | None) -> dict[str, Any] | None:
        if not w:
            return None
        return {"success": w["success"], "keys_pressed": w["steps"], "confirmation_announced": w.get("announced", False),
                "blocked_at": [f["message"] for f in w.get("findings", [])][:2],
                "screen_reader_said": [s for s in w.get("spoken", []) if s][:6]}
    return {"page": page, "task": before.get("goal"), "before": one(before), "after": one(after)}


def template(f: dict[str, Any]) -> Story:
    b, a = f["before"], f["after"]
    fr, dj = [], []
    if b and not b["success"]:
        why = b["blocked_at"][0] if b["blocked_at"] else "le lecteur d'écran ne me disait pas quoi remplir"
        fr.append(f"Avant, j'ai été bloquée sur « {f['page']} » : {why}")
        dj.append(f"قبل، تبلوكيت في « {f['page']} »، القارئ متاعي ما قاللي شنوّة نعمّر.")
    elif b:
        fr.append(f"Avant, j'arrivais au bout de « {f['page']} » en {b['keys_pressed']} touches.")
        dj.append(f"قبل، كمّلت « {f['page']} » في {b['keys_pressed']} ضغطات.")
    if a and a["success"]:
        ann = " et on m'a annoncé la confirmation" if a["confirmation_announced"] else ", mais la confirmation ne m'a pas été annoncée"
        fr.append(f"Après le correctif, j'ai terminé seule en {a['keys_pressed']} touches{ann}.")
        dj.append(f"بعد التصليح، كمّلت وحدي في {a['keys_pressed']} ضغطات" + (" وسمعت التأكيد." if a["confirmation_announced"] else "، أما التأكيد ما سمعتوش."))
    elif a:
        fr.append("Après le correctif, je suis encore bloquée : il faut une personne pour finir.")
        dj.append("بعد التصليح، مازلت مبلوكية، لازم إنسان يكمّل الخدمة.")
    return Story(fr=" ".join(fr), derja=" ".join(dj))


def honest(s: Story, f: dict[str, Any]) -> bool:
    text = s.fr + " " + s.derja
    allowed = set(re.findall(r"\d+", str(f)))
    return not BANNED.search(text) and set(re.findall(r"\d+", text)) <= allowed


async def narrate(before_scan: dict[str, Any], after_scan: dict[str, Any] | None, use_llm: bool,
                  goals: dict[str, Any] | None = None) -> dict[str, dict[str, str]]:
    bw = {w["page"]: w for w in before_scan.get("walks", []) if w["persona"] == "blind" and not w.get("error")}
    aw = {w["page"]: w for w in (after_scan or {}).get("walks", []) if w["persona"] == "blind" and not w.get("error")}
    out: dict[str, dict[str, str]] = {}
    b = budget("narrator", None)
    for page, w in bw.items():
        f = facts(page, {**w, "goal": (goals or {}).get(page)}, aw.get(page) if after_scan is not None else None)
        story, source = template(f), "template"
        if use_llm and llm.enabled():
            try:
                s = await llm.ask_json(Story, SYSTEM, [{"type": "text", "text": str(f)}], b, log, max_tokens=600, tier="cheap")
                if honest(s, f):
                    story, source = s, "llm"
                else:
                    log("narration_refused", page=page, reason="number or wording not in the facts")
            except (llm.LLMFailed, BudgetExceeded) as e:
                log("narration_llm_failed", page=page, error=str(e)[:200])
        out[page] = {"fr": story.fr, "derja": story.derja, "source": source}
    return out


def report_lines(stories: dict[str, dict[str, str]] | None) -> list[str]:
    if not stories:
        return []
    L = ["### 🎙️ Amira raconte (persona aveugle, à la première personne)", ""]
    for page, s in stories.items():
        L += [f"**`{page}`** — {s['fr']}", "", f"> {s['derja']}", ""]
    L += ["_Récit construit uniquement sur les faits mesurés par le parcours (réussite, touches, annonces). "
          + ("Reformulé par l'IA puis vérifié : aucun chiffre hors des faits._" if any(s["source"] == "llm" for s in stories.values())
             else "Modèle de texte fixe, sans IA._"), ""]
    return L
