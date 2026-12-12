"""AUDIT: a vision LLM, used ONLY where rule engines are blind:
  1. alt-text quality (an alt exists but says nothing: "image", a file name, the wrong meaning),
  2. visible focus (can a sighted keyboard user see where focus is?),
  3. right-to-left focus order on Arabic pages.
Everything else stays with axe-core and the walker. Without ANTHROPIC_API_KEY the auditor does not run,
and the report says so.
"""
from __future__ import annotations

import asyncio
import base64
from typing import Any, Literal

from playwright.async_api import async_playwright
from pydantic import BaseModel, Field

from . import REPORTS, llm
from .browser import launch
from .harness import BudgetExceeded, Log, budget

log = Log("auditor")


class AuditFinding(BaseModel):
    check: Literal["alt-quality", "focus-visible", "rtl-focus-order"]
    rule: str = Field(pattern="^(alt-quality|focus-not-visible|rtl-focus-order)$")
    wcag: list[str]
    impact: Literal["critical", "serious", "moderate", "minor"]
    data_src: str | None = None
    message: str = Field(max_length=400)


class AuditOutput(BaseModel):
    findings: list[AuditFinding]


SYSTEM = """You are an accessibility auditor with vision. You ONLY judge three things that rule engines cannot:
1. alt-quality (WCAG 1.1.1): for each image WITH an alt text, does the alt convey the image's purpose on this page,
   in the page language? Empty alt is fine for decorative images. Missing alt is NOT your job.
2. focus-not-visible (WCAG 2.4.7): in the focus screenshots, can a sighted user see which element has focus?
3. rtl-focus-order (WCAG 2.4.3): on Arabic (RTL) pages, does the Tab order follow right-to-left, top-to-bottom reading order?
Report only real problems, with the data_src given for the element. No problem → empty list."""

JS_IMAGES = """() => Array.from(document.querySelectorAll('img')).filter(i => i.hasAttribute('alt')).map(i => ({
  alt: i.getAttribute('alt'), src: i.getAttribute('src'), data_src: i.getAttribute('data-src') }))"""


async def _page_material(page, url: str, p: dict[str, Any]) -> list[dict[str, Any]]:
    await page.goto(url, wait_until="networkidle")
    parts: list[dict[str, Any]] = [{"type": "text", "text": f"Page {p['id']} — content language {p['lang']['content_lang']}, "
                                                             f"declared lang={p['lang']['lang']} dir={p['lang']['dir']} css direction={p['lang']['css_direction']}"}]
    for img in await page.evaluate(JS_IMAGES):
        el = page.locator(f'img[src="{img["src"]}"]').first
        png = await el.screenshot()
        parts += [{"type": "text", "text": f"Image {img['src']} (data_src {img['data_src']}) alt=\"{img['alt']}\":"},
                  {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(png).decode()}}]
    order = "\n".join(f"{i + 1}. {t['announced'] or t['tag']} at x={t['rect'][0]} y={t['rect'][1]} (data_src {t['data_src']})"
                      for i, t in enumerate(p["tab_order"]))
    parts.append({"type": "text", "text": f"Tab order:\n{order}"})
    for t in p["tab_order"][:6]:   # what focus looks like on the first stops
        await page.keyboard.press("Tab")
        png = await page.screenshot(clip={"x": max(t["rect"][0] - 20, 0), "y": max(t["rect"][1] - 20, 0),
                                          "width": t["rect"][2] + 40, "height": t["rect"][3] + 40})
        parts += [{"type": "text", "text": f"Focus on {t['announced'] or t['tag']} (data_src {t['data_src']}):"},
                  {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(png).decode()}}]
    return parts


async def audit_pages(scan: dict[str, Any], config: dict[str, Any], base_url: str | None = None) -> dict[str, Any]:
    if not llm.enabled():
        log("not_run", reason="no ANTHROPIC_API_KEY")
        return {"status": "not_run", "reason": "pas de clé API (ANTHROPIC_API_KEY ou GEMINI_API_KEY)", "findings": []}
    base = (base_url or config["base_url"]).rstrip("/")
    findings: list[dict[str, Any]] = []
    errors = []
    async with async_playwright() as pw:
        b = await launch(pw)
        try:
            for p in scan["pages"]:
                page = await b.new_page(viewport={"width": 1100, "height": 900})
                try:
                    parts = await _page_material(page, base + config["pages"][[c["id"] for c in config["pages"]].index(p["id"])]["path"], p)
                    out = await llm.ask_json(AuditOutput, SYSTEM, parts, budget("auditor", config.get("budgets")), log, max_tokens=1500)
                    findings += [{**f.model_dump(), "page": p["id"]} for f in out.findings]
                except (llm.LLMFailed, BudgetExceeded) as e:
                    errors.append(f"{p['id']}: {e}")
                except Exception as e:
                    errors.append(f"{p['id']}: {type(e).__name__}: {e}")
                finally:
                    await page.close()
        finally:
            await b.close()
    log("audited", findings=len(findings), errors=errors)
    return {"status": "ok" if not errors else ("partial" if findings else "failed"), "reason": "; ".join(errors) or None,
            "findings": findings}
