"""Success is decided by code on what a person can perceive: a hidden confirmation already in the DOM is not a success."""
import asyncio

from playwright.async_api import async_playwright

from a11y_agent import walker
from a11y_agent.browser import SRC_HELPER, launch
from a11y_agent.walker import Action, Walk

TASK = {"goal": "S'inscrire", "success_text": "Inscription OK",
        "steps": [{"do": "fill", "role": "textbox", "name": "Nom", "label": "Nom", "value": "Amira"},
                  {"do": "press", "role": "button", "name": "Envoyer", "label": "Envoyer"}]}

UNLABELED = """<main><form onsubmit="event.preventDefault(); document.getElementById('ok').hidden = false;">
  <span>Nom</span> <input> <button>Envoyer</button></form><p id="ok" hidden>Inscription OK</p></main>"""
LABELED = """<main><form onsubmit="event.preventDefault(); document.getElementById('ok').textContent = 'Inscription OK';">
  <label>Nom <input></label> <button>Envoyer</button></form><p id="ok" role="status"></p></main>"""


def walk(html: str, persona: str = "blind", driver: str = "scripted", max_steps: int = 40) -> dict:
    async def go():
        async with async_playwright() as pw:
            b = await launch(pw)
            try:
                ctx = await b.new_context()
                await ctx.add_init_script(SRC_HELPER)
                page = await ctx.new_page()
                await page.set_content(html)
                return await Walk(page, persona, TASK, "t").run(driver, max_steps)
            finally:
                await b.close()
    return asyncio.run(go())


def test_hidden_confirmation_is_not_success():
    w = walk(UNLABELED)
    assert not w["success"] and w["steps"] == 0
    assert w["blocked"] == "bloquée à l'étape « Nom » : champ sans nom pour le lecteur d'écran" and w["error"] is None
    assert "name-missing" in {f["rule"] for f in w["findings"]}


def test_labeled_field_and_status_message_succeed():
    w = walk(LABELED)
    assert w["success"] and w["announced"] and w["error"] is None and w["blocked"] is None
    assert w["steps"] > 0


def test_llm_driver_does_not_stop_on_hidden_confirmation(monkeypatch):
    async def tab(*a, **kw):
        return Action(action="tab", reason="chercher le champ Nom")
    monkeypatch.setattr(walker.llm, "ask_json", tab)
    w = walk(UNLABELED, driver="llm", max_steps=3)
    assert w["steps"] == 3, "the hidden <p> must not end the walk after the first key"
    assert not w["success"]
