"""WALK: try the real task the way three people would, with the keyboard only.

Personas
  blind      — knows the page only through the accessibility tree (role + accessible name), like NVDA.
  keyboard   — sighted, no mouse: finds things by their visible text, moves with Tab / Shift+Tab.
  low_vision — like keyboard, at 200% zoom on a 320 px wide screen (WCAG reflow).
Keys only: Tab, Shift+Tab, Enter, Space, Escape, typing. Max 25 steps per walk.

Drivers
  llm      — an LLM agent gets the persona's observation and the GOAL, and picks one key per turn.
  scripted — deterministic replay of the task's steps with the same keyboard rules (no LLM).
A page whose task has only "goal" + "success_text" (no "steps") is walked by the llm driver, or skipped without a key.
Whatever the driver, success is decided by code (the success text appears), never by the model.
Code also detects keyboard traps, status messages that are not announced, and reflow failures.
"""
from __future__ import annotations

import asyncio
import base64
import os
import re
import time
from typing import Any, Literal

from playwright.async_api import Page, async_playwright
from pydantic import BaseModel, Field

from . import llm
from .browser import SRC_HELPER, launch
from .harness import BudgetExceeded, Log, budget

log = Log("walker")
MAX_TABS = 40

PERSONAS: dict[str, dict[str, Any]] = {
    "blind": {"label": "Personne aveugle (lecteur d'écran)", "viewport": {"width": 1100, "height": 900}, "scale": 1},
    "keyboard": {"label": "Personne au clavier seul", "viewport": {"width": 1100, "height": 900}, "scale": 1},
    "low_vision": {"label": "Personne malvoyante (zoom 200 %, 320 px)", "viewport": {"width": 320, "height": 640}, "scale": 2},
    # Dyslexia / attention: asks the system to reduce motion, uses the keyboard, and counts what pulls the eye away.
    "attention": {"label": "Attention / dyslexie (animations réduites)", "viewport": {"width": 1100, "height": 900}, "scale": 1,
                  "reduced_motion": "reduce"},
}

JS_FOCUS = """() => { const el = document.activeElement;
  if (!el || el === document.body) return null;
  if (!el.dataset.a11yId) el.dataset.a11yId = Math.random().toString(36).slice(2, 9);
  let fixed = null;
  for (let p = el; p; p = p.parentElement) if (getComputedStyle(p).position === 'fixed') { fixed = p; break; }
  const dialog = fixed ? (fixed.firstElementChild || fixed) : null;
  return { id: el.dataset.a11yId, tag: el.tagName.toLowerCase(), text: (el.innerText || el.value || '').trim().slice(0, 60),
           data_src: __src(el),
           dialog_src: __src(dialog) }; }"""

JS_LIVE = """(text) => {
  // only text a person can perceive: a confirmation already in the DOM but hidden is not a success
  const shown = e => !e.closest('[hidden],[aria-hidden="true"]') &&
    (e.checkVisibility ? e.checkVisibility({checkVisibilityCSS: true})
                       : e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden');
  const all = Array.from(document.querySelectorAll('body *')).filter(e =>
    (e.children.length === 0 ? e.textContent.includes(text) : Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.includes(text)))
    && shown(e));
  const el = all[0]; if (!el) return null;
  return { announced: !!el.closest('[aria-live]:not([aria-live="off"]),[role=status],[role=alert],output'),
           data_src: __src(el) }; }"""

JS_DIALOG_CLICKABLES = """() => { const fixed = Array.from(document.querySelectorAll('body *')).find(e => getComputedStyle(e).position === 'fixed');
  if (!fixed) return [];
  return Array.from(fixed.querySelectorAll('*')).filter(el => getComputedStyle(el).cursor === 'pointer'
      && !el.matches('a[href],button,input,select,textarea,label,[tabindex]') && !el.closest('a[href],button,label,[tabindex]'))
    .map(el => ({ text: el.innerText.trim().slice(0, 40), data_src: __src(el) })); }"""

JS_TARGET_AFTER_TEXT = """(re) => { const rx = new RegExp(re, 'i');
  const els = Array.from(document.querySelectorAll('body *')).filter(e => e.offsetParent !== null);
  const exact = new RegExp('^\\\\s*(?:' + re + ')\\\\s*[:*]?\\\\s*$', 'i');   // a label of its own first ("E-mail"), then any text containing it
  const own = (r) => els.find(e => Array.from(e.childNodes).some(n => n.nodeType === 3 && r.test(n.textContent)));
  const hit = own(exact) || own(rx);
  if (!hit) return null;
  if (!hit.dataset.a11yId) hit.dataset.a11yId = Math.random().toString(36).slice(2, 9);
  if (hit.matches('input,select,textarea,button,a[href]') || getComputedStyle(hit).cursor === 'pointer' ||
      hit.closest('button,a[href],label')) {
    const host = hit.closest('button,a[href]') || hit;
    if (!host.dataset.a11yId) host.dataset.a11yId = Math.random().toString(36).slice(2, 9);
    const inLabel = hit.closest('label'); const ctl = inLabel && inLabel.control;
    const t = ctl || host; if (!t.dataset.a11yId) t.dataset.a11yId = Math.random().toString(36).slice(2, 9);
    return { id: t.dataset.a11yId, tag: t.tagName.toLowerCase(), data_src: __src(t) };
  }
  const all = Array.from(document.querySelectorAll('input,select,textarea'));
  const next = all.find(c => hit.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING);
  if (!next) return null;
  if (!next.dataset.a11yId) next.dataset.a11yId = Math.random().toString(36).slice(2, 9);
  return { id: next.dataset.a11yId, tag: next.tagName.toLowerCase(), data_src: __src(next) }; }"""


class Action(BaseModel):
    action: Literal["tab", "shift_tab", "enter", "space", "escape", "type", "done", "stuck"]
    text: str | None = Field(default=None, max_length=200)
    reason: str = Field(max_length=300)


class Walk:
    def __init__(self, page: Page, persona: str, task: dict[str, Any], page_id: str) -> None:
        self.page, self.persona, self.task, self.page_id = page, persona, task, page_id
        self.path: list[dict[str, Any]] = []
        self.findings: list[dict[str, Any]] = []
        self.steps = 0
        self.blocked: str | None = None   # why the scripted walk stopped before its last step

    # --- observation & keys ------------------------------------------------------------
    async def focus(self) -> dict[str, Any] | None:
        f = await self.page.evaluate(JS_FOCUS)
        if f:
            try:
                f["announced"] = (await self.page.locator(":focus").aria_snapshot(timeout=800)).splitlines()[0].lstrip("- ")
            except Exception:
                f["announced"] = ""
        return f

    async def key(self, k: str, why: str = "") -> dict[str, Any] | None:
        self.steps += 1
        await self.page.keyboard.press(k)
        await self.page.wait_for_timeout(30)
        f = await self.focus()
        self.path.append({"key": k, "why": why, "focus": f})
        return f

    async def type(self, text: str) -> None:
        self.steps += 1
        await self.page.keyboard.type(text)
        self.path.append({"key": f"type «{text}»", "focus": await self.focus()})

    def find(self, rule: str, wcag: list[str], msg: str, data_src: str | None, impact: str = "critical") -> None:
        if not any(x["rule"] == rule and x["data_src"] == data_src for x in self.findings):
            self.findings.append({"rule": rule, "wcag": wcag, "impact": impact, "message": msg, "data_src": data_src,
                                  "persona": self.persona, "page": self.page_id})

    # --- scripted driver ---------------------------------------------------------------
    async def target(self, step: dict[str, Any]) -> dict[str, Any] | None:
        if self.persona == "blind":
            loc = self.page.get_by_role(step["role"], name=re.compile(step["name"], re.I)).first
            if not await loc.count():
                vis = await self.page.evaluate(JS_TARGET_AFTER_TEXT, re.escape(step.get("label", step["name"])))
                why = (f"« {step.get('label')} » est affiché mais le lecteur d'écran n'expose aucun {step['role']} portant ce nom."
                       if vis else f"aucun {step['role']} nommé « {step['name']} »")
                rule = "clickable-not-focusable" if step["role"] == "button" and vis and vis["tag"] not in ("button", "a") else "name-missing"
                self.find(rule, ["4.1.2", "2.1.1"] if rule.startswith("click") else ["4.1.2", "1.3.1"], why, vis and vis["data_src"])
                return None
            return await loc.evaluate("el => { if (!el.dataset.a11yId) el.dataset.a11yId = Math.random().toString(36).slice(2,9);"
                                      " return { id: el.dataset.a11yId, tag: el.tagName.toLowerCase(),"
                                      " data_src: __src(el) }; }")
        t = await self.page.evaluate(JS_TARGET_AFTER_TEXT, re.escape(step.get("label", step["name"])))
        if not t:
            self.find("target-not-visible", ["1.4.10"], f"« {step.get('label')} » introuvable à l'écran", None, "serious")
        return t

    async def reach(self, t: dict[str, Any], step: dict[str, Any]) -> bool:
        """Tab forward until the target has focus; a full loop through the page means it never will."""
        f = await self.focus()
        seen: set[str] = set()
        for _ in range(MAX_TABS):
            if f and f["id"] == t["id"]:
                return True
            if f:
                if f["id"] in seen:
                    break
                seen.add(f["id"])
            if self.steps >= self.max_steps:
                return False
            f = await self.key("Tab", f"aller à « {step.get('label', step.get('name'))} »")
        self.find("clickable-not-focusable", ["2.1.1"], f"« {step.get('label', step.get('name'))} » ne reçoit jamais le focus avec Tab.",
                  t["data_src"])
        return False

    async def leave_dialog(self) -> bool:
        f = await self.focus()
        dialog = f and f["dialog_src"]
        if not dialog:
            return True
        f = await self.key("Escape", "fermer la fenêtre")
        if not (f and f["dialog_src"]):
            return True
        seen: set[Any] = set()
        for _ in range(12):  # look for a way out: a focusable close button, or focus leaving the dialog
            f = await self.key("Tab", "chercher une sortie")
            if not f or not f["dialog_src"]:
                return True
            if re.search(r"^(×|x|fermer|إغلاق|close)$", f["text"] or "", re.I):
                await self.key("Enter", "fermer")
                return True
            if f["id"] in seen and len(seen) >= 1 and _ > 4:
                break
            seen.add(f["id"])
        self.find("keyboard-trap", ["2.1.2"], "Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur.", dialog)
        for c in await self.page.evaluate(JS_DIALOG_CLICKABLES):
            self.find("clickable-not-focusable", ["2.1.1", "2.1.2"],
                      f"La seule sortie « {c['text']} » est un élément cliquable que le clavier n'atteint pas.", c["data_src"])
        return False

    def block(self, step: dict[str, Any], why: str) -> None:
        self.blocked = f"bloquée à l'étape « {step.get('label', step.get('name', step['do']))} » : {why}"

    async def scripted(self) -> None:
        for step in self.task["steps"]:
            if self.steps >= self.max_steps:
                return self.block(step, f"limite de {self.max_steps} touches atteinte")
            if step["do"] == "leave_dialog":
                if not await self.leave_dialog():
                    return self.block(step, "piège clavier, impossible de quitter la fenêtre")
                continue
            t = await self.target(step)
            if not t:
                field = step["role"] in ("textbox", "combobox", "spinbutton", "searchbox", "checkbox", "radio")
                return self.block(step, ("champ sans nom" if field else "élément sans nom") + " pour le lecteur d'écran"
                                  if self.persona == "blind" else "introuvable à l'écran")
            if not await self.reach(t, step):
                return self.block(step, "jamais atteint avec Tab" if self.steps < self.max_steps
                                  else f"limite de {self.max_steps} touches atteinte")
            if step["do"] == "fill":
                await self.type(step["value"])
            elif step["do"] == "select":
                await self.page.locator(":focus").select_option(step["value"])  # native <select> is keyboard-operable
                self.steps += 1
                self.path.append({"key": f"choisir {step['value']}", "focus": await self.focus()})
            elif step["do"] == "check":
                await self.key("Space", "cocher")
            elif step["do"] == "press":
                await self.key("Enter", "activer")
                await self.page.wait_for_timeout(150)

    # --- LLM driver -------------------------------------------------------------------
    async def observe(self) -> list[dict[str, Any]]:
        f = await self.focus()
        live = await self.page.evaluate("() => Array.from(document.querySelectorAll('[aria-live],[role=status],[role=alert]')).map(e => e.innerText).join(' | ')")
        head = f"Focus: {f['announced'] if f else '(nothing focused)'}"
        if self.persona == "blind":
            aria = (await self.page.locator("body").aria_snapshot())[:3500]
            return [{"type": "text", "text": f"{head}\nAnnounced live messages: {live or '(none)'}\nAccessibility tree:\n{aria}"}]
        png = await self.page.screenshot()
        return [{"type": "text", "text": f"{head}. Visible text of the focused element: {f and f['text']}"},
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(png).decode()}}]

    async def llm_drive(self, overrides: dict[str, Any] | None) -> None:
        b = budget("walker", overrides)
        who = {"blind": "You are blind and use a screen reader. You only know what the accessibility tree and announcements say.",
               "keyboard": "You cannot use a mouse. You see the screen and use only the keyboard.",
               "low_vision": "You have low vision: the page is zoomed to 200% on a small screen. You use only the keyboard.",
               "attention": "You have dyslexia and are easily distracted: you asked your system to reduce motion. You use only the keyboard."}[self.persona]
        system = (f"{who}\nGoal: {self.task['goal']}\nEach turn choose ONE key action. 'type' types text into the focused field. "
                  "Say 'done' when the page confirms success, 'stuck' if you cannot go on.")
        history: list[str] = []
        while self.steps < self.max_steps:
            obs = await self.observe()
            obs.append({"type": "text", "text": "Previous actions: " + ("; ".join(history[-10:]) or "(none)")})
            a = await llm.ask_json(Action, system, obs, b, log, max_tokens=300, tier="cheap")
            history.append(f"{a.action}{' ' + repr(a.text) if a.text else ''}")
            if a.action in ("done", "stuck"):
                self.path.append({"key": a.action, "why": a.reason, "focus": await self.focus()})
                if a.action == "stuck":
                    f = await self.focus()
                    if f and f["dialog_src"] and sum(h == "escape" for h in history) >= 1:
                        self.find("keyboard-trap", ["2.1.2"], a.reason, f["dialog_src"])
                return
            if a.action == "type":
                await self.type(a.text or "")
            else:
                await self.key({"tab": "Tab", "shift_tab": "Shift+Tab", "enter": "Enter", "space": "Space", "escape": "Escape"}[a.action], a.reason)
            if await self.page.evaluate(JS_LIVE, self.task["success_text"]):   # visible text only, as in run()
                return

    # --- run --------------------------------------------------------------------------
    async def run(self, driver: str, max_steps: int, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        self.max_steps = max_steps
        t0 = time.time()
        error, note = None, None
        try:
            if driver == "llm":
                await self.llm_drive(overrides)
            else:
                await self.scripted()
        except (llm.LLMFailed, BudgetExceeded) as e:
            error = str(e)
            if driver == "llm" and self.task.get("steps"):   # AI unavailable: replay the written steps instead
                log("walk_fallback_scripted", page=self.page_id, persona=self.persona, error=error[:200])
                await self.page.reload(wait_until="networkidle")
                self.steps, self.path, self.findings, self.blocked = 0, [], [], None
                driver, error, note = "scripted", None, "IA indisponible : étapes écrites rejouées"
                await self.scripted()
        await self.page.wait_for_timeout(200)
        live = await self.page.evaluate(JS_LIVE, self.task["success_text"])
        success = bool(live) and not self.blocked
        if success and self.persona == "blind" and not live["announced"]:
            self.find("status-not-announced", ["4.1.3"], "La confirmation s'affiche mais le lecteur d'écran ne l'annonce pas.",
                      live["data_src"], "serious")
        distractions: list[dict[str, Any]] = []
        if self.persona == "attention":   # measured on the page as this person sees it (reduced motion requested)
            from .perceiver import JS_READING
            distractions = [{"rule": r["rule"], "data_src": r["data_src"], "text": r["text"]}
                            for r in await self.page.evaluate(JS_READING)]
        if self.persona == "low_vision":
            overflow = await self.page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if overflow > 4:
                self.find("reflow", ["1.4.10"], f"Défilement horizontal de {overflow}px à 320 px de large.", None, "serious")
        return {"page": self.page_id, "persona": self.persona, "driver": driver, "success": success,
                "announced": bool(live and live["announced"]), "steps": self.steps, "error": error, "blocked": self.blocked, "note": note,
                "duration_s": round(time.time() - t0, 2), "findings": self.findings, "distractions": distractions,
                "spoken": [p["focus"]["announced"] for p in self.path if p.get("focus") and p["key"] in ("Tab", "Shift+Tab")],
                "path": self.path}


def known_personas(names: list[str]) -> list[str]:
    """Drop personas this agent version does not have (a PR's config may name one added in that PR: CI runs main's agent)."""
    for n in names:
        if n not in PERSONAS:
            print(f"walker: unknown persona '{n}', skipped (this agent version has: {', '.join(PERSONAS)})")
            log("persona_skipped", persona=n, reason="unknown to this agent version")
    return [n for n in names if n in PERSONAS]


def page_driver(task: dict[str, Any], driver: str) -> str | None:
    """A task with hand-written steps can be replayed; a task with only a goal sentence needs the AI to choose the keys."""
    if not task.get("goal") or not task.get("success_text"):
        raise ValueError("each page task needs \"goal\" and \"success_text\" (success is checked by code, not by the model)")
    if driver == "llm" or task.get("steps"):
        return driver
    return "llm" if llm.enabled() else None


async def walk_all(config: dict[str, Any], base_url: str | None = None) -> list[dict[str, Any]]:
    wc = config.get("walker", {})
    driver = os.environ.get("A11Y_WALKER") or wc.get("driver", "auto")
    # auto: Claude (Haiku, cheap tier) chooses the keys when a Claude key is set; Gemini's free quota is too
    # small for ~100 walker steps, and replay alone can't drive a new walk, so those stay scripted
    driver = ("llm" if llm.provider() == "anthropic" else "scripted") if driver == "auto" else driver
    base = (base_url or config["base_url"]).rstrip("/")
    out = []
    async with async_playwright() as pw:
        b = await launch(pw)
        try:
            async def one(spec: dict[str, Any], persona: str) -> dict[str, Any] | None:
                d = page_driver(spec["task"], driver)
                if d is None:
                    log("walk_skipped", page=spec["id"], persona=persona,
                        reason="task has no steps and no AI key: give \"steps\" or set ANTHROPIC_API_KEY / GROQ_API_KEY / GEMINI_API_KEY")
                    return None
                p = PERSONAS[persona]
                ctx = await b.new_context(viewport=p["viewport"], device_scale_factor=p["scale"],
                                          reduced_motion=p.get("reduced_motion", "no-preference"))
                await ctx.add_init_script(SRC_HELPER)
                page = await ctx.new_page()
                await page.goto(base + spec["path"], wait_until="networkidle")
                limit = wc.get("max_steps", 25) if d == "llm" else wc.get("max_keys_scripted", 80)
                r = await Walk(page, persona, spec["task"], spec["id"]).run(d, limit, config.get("budgets"))
                await ctx.close()
                log("walk", page=spec["id"], persona=persona, driver=d, success=r["success"], steps=r["steps"],
                    findings=[f["rule"] for f in r["findings"]])
                return r
            jobs = [one(s, per) for s in config["pages"] if s.get("task") for per in known_personas(wc.get("personas", list(PERSONAS)))]
            out = [r for r in await asyncio.gather(*jobs) if r]
        finally:
            await b.close()
    return out


def summary(walks: list[dict[str, Any]]) -> str:
    lines = []
    for w in walks:
        lines.append(f"{w['page']:<12} {w['persona']:<11} [{w['driver']}] {'✅ réussi' if w['success'] else '❌ bloqué'}"
                     f" en {w['steps']} touches" + (f" · {w['error']}" if w["error"] else "") + (f" · {w['blocked']}" if w.get("blocked") else "") + (f" · {w['note']}" if w.get("note") else "")
                     + (f" · {len(w['distractions'])} gêne(s) de lecture/attention" if w.get("distractions") else ""))
        for f in w["findings"]:
            lines.append(f"     {f['rule']:<24} WCAG {','.join(f['wcag']):<10} {f['data_src'] or '?'} — {f['message'][:90]}")
    return "\n".join(lines)


if __name__ == "__main__":
    import json

    from . import REPORTS, ROOT
    cfg = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))
    ws = asyncio.run(walk_all(cfg))
    (REPORTS / "walks.json").write_text(json.dumps(ws, ensure_ascii=False, indent=2), encoding="utf-8")
    print(summary(ws))
