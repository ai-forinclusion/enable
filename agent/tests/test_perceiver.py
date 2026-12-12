"""Smoke test: every planted barrier must be detected, so the demo can never silently drift.
Needs the demo app served on :4173 (`make test` does that)."""
import asyncio
import json

import pytest
from playwright.async_api import async_playwright

from a11y_agent import ROOT
from a11y_agent.browser import launch
from a11y_agent.perceiver import lang_issues, perceive, wcag_from_tags

CONFIG = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def scan():
    return {p["id"]: p for p in asyncio.run(perceive(CONFIG))["pages"]}


def found(page, rule, src_prefix):
    for v in page["axe"]["violations"]:
        if v["rule"] == rule and any((n["data_src"] or "").startswith(src_prefix) for n in v["nodes"]):
            return True
    return any(i["rule"] == rule for i in page["lang_issues"])


def test_wcag_tag_parsing():
    assert wcag_from_tags(["wcag2a", "wcag111", "wcag1410", "cat.color"]) == ["1.1.1", "1.4.10"]


def test_lang_rules():
    ar = {"lang": "fr", "dir": None, "content_lang": "ar", "main_src": "x:1"}
    assert {i["rule"] for i in lang_issues(ar)} == {"lang-mismatch", "dir-missing"}
    assert lang_issues({"lang": "ar", "dir": "rtl", "content_lang": "ar", "main_src": None}) == []


def test_french_page_barriers(scan):
    p = scan["inscription"]
    assert found(p, "image-alt", "src/pages/Inscription.tsx")
    assert found(p, "label", "src/pages/Inscription.tsx")
    assert found(p, "color-contrast", "src/pages/Inscription.tsx")
    assert found(p, "button-name", "src/App.tsx")
    assert any("Valider" in u["text"] and u["data_src"].startswith("src/pages/Inscription.tsx")
               for u in p["unreachable_clickables"])
    assert p["lang_issues"] == [], "the French page declares lang=fr correctly"


def test_arabic_page_barriers(scan):
    p = scan["facture"]
    assert found(p, "image-alt", "src/pages/Facture.tsx")
    assert found(p, "label", "src/pages/Facture.tsx")
    assert {i["rule"] for i in p["lang_issues"]} == {"lang-mismatch", "dir-missing"}
    assert p["lang"]["css_direction"] == "rtl", "looks RTL to sighted users, but not in the semantics"


def test_every_node_maps_to_source(scan):
    for p in scan.values():
        for v in p["axe"]["violations"]:
            for n in v["nodes"]:
                assert n["data_src"] and ":" in n["data_src"], (v["rule"], n["target"])


def test_modal_keyboard_trap_is_planted():
    """Detection is the walker's job (M4); this guards that the trap exists for the demo."""
    async def run():
        async with async_playwright() as pw:
            b = await launch(pw)
            page = await b.new_page()
            await page.goto(CONFIG["base_url"] + "/facture")
            await page.get_by_role("button", name="اقرأ شروط الدفع").click()
            await page.keyboard.press("Escape")
            for _ in range(8):
                await page.keyboard.press("Tab")
            inside = await page.evaluate("() => !!document.activeElement.closest('.modal')")
            still_open = await page.locator(".modal").count()
            await b.close()
            return inside, still_open
    inside, still_open = asyncio.run(run())
    assert inside and still_open == 1
