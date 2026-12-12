"""PERCEIVE: what the running app exposes, page by page, with no LLM.

For each page: axe-core violations (with the data-src file:line of each node), the ARIA
snapshot a screen reader works from, language/direction checks for Arabic and French,
a Tab walk (focus order, visible focus, clickables the keyboard never reaches) and a screenshot.
Output: reports/scan.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import time
from pathlib import Path
from typing import Any, Literal

from playwright.async_api import Page, async_playwright

from . import HOME, REPORTS, ROOT
from .browser import launch
from .harness import Log

AXE = HOME / "node_modules" / "axe-core" / "axe.min.js"
log = Log("perceiver")

# Each JS snippet runs in the page and only reads the DOM.
JS_NODE_SRC = """(sel) => { const el = document.querySelector(sel);
  const host = el && el.closest('[data-src]'); return host ? host.getAttribute('data-src') : null; }"""

JS_LANG = r"""() => {
  const text = document.body.innerText;
  const ar = (text.match(/[؀-ۿ]/g) || []).length;
  const lat = (text.match(/[A-Za-zÀ-ÿ]/g) || []).length;
  const main = document.querySelector('main') || document.body;
  const cssDir = getComputedStyle(main).direction;
  const mainText = main.innerText;
  const mainAr = (mainText.match(/[؀-ۿ]/g) || []).length;
  const mainLat = (mainText.match(/[A-Za-zÀ-ÿ]/g) || []).length;
  const langEl = main.closest('[lang]'), dirEl = main.closest('[dir]');
  // Latin script: French or English by common words; too few words → unknown, never guessed.
  const words = (mainText.toLowerCase().match(/[a-zà-ÿ']+/g) || []);
  const FR = new Set(['le','la','les','des','du','de','et','est','une','un','pour','vous','votre','pas','sur','au','aux','dans','avec','ce','cette','qui','que','ne','à']);
  const EN = new Set(['the','and','is','are','you','your','to','of','in','for','not','this','that','with','on','be','was','page','must','log']);
  const fr = words.filter(w => FR.has(w)).length, en = words.filter(w => EN.has(w)).length;
  const latinLang = (fr + en < 3) ? null : (fr > en * 1.5 ? 'fr' : (en > fr * 1.5 ? 'en' : null));
  return { lang: langEl ? langEl.getAttribute('lang') : null, dir: dirEl ? dirEl.getAttribute('dir') : null,
           html_lang: document.documentElement.getAttribute('lang'),
           css_direction: cssDir, arabic_chars: ar, latin_chars: lat,
           content_lang: (mainAr * 2 > mainLat) ? 'ar' : latinLang,
           main_src: main.getAttribute('data-src') };
}"""

# Attention / dyslexia: what makes a page hard to read or to stay focused on. Run with reduced motion
# requested, as such a user would set it. Only measured CSS facts; thresholds are reading guidance
# (WCAG 1.4.8, AAA; British Dyslexia Association style guide), except motion (2.2.2) and bypass (2.4.1), level A.
JS_READING = r"""() => {
  const out = []; const seen = new Set();
  const src = (el) => el.closest('[data-src]')?.getAttribute('data-src') || null;
  const add = (rule, wcag, impact, el, msg, prop, value) => {
    const k = rule + '|' + (src(el) || el.className || el.tagName);
    if (seen.has(k)) return; seen.add(k);
    out.push({ rule, wcag, impact, message: msg, data_src: src(el), classes: (typeof el.className === 'string' ? el.className : '').split(/\s+/).filter(Boolean),
               prop, value, text: (el.innerText || '').trim().slice(0, 60) });
  };
  const visible = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  // 1. Moving content that keeps moving although the user asked for reduced motion
  for (const a of document.getAnimations()) {
    const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {};
    const el = a.effect && a.effect.target;
    if (el && a.playState === 'running' && (t.iterations === Infinity || (t.duration || 0) > 5000))
      add('motion-ignores-reduce', ['2.2.2'], 'serious', el, 'Contenu animé en boucle, même quand la personne demande « réduire les animations ».', 'animation', String(t.iterations));
  }
  document.querySelectorAll('marquee, video[autoplay]').forEach(el => add('motion-ignores-reduce', ['2.2.2'], 'serious', el,
      'Défilement ou vidéo qui démarre seul, sans bouton pause.', 'element', el.tagName.toLowerCase()));
  // 2. Text blocks: justified, tight lines, small, all caps
  const blocks = Array.from(document.querySelectorAll('p, li, td, dd, blockquote, article, section, div, span'))
    .filter(el => visible(el) && Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim().length > 30));
  for (const el of blocks) {
    const cs = getComputedStyle(el); const text = el.innerText.trim(); const fs = parseFloat(cs.fontSize);
    const lh = cs.lineHeight === 'normal' ? 1.2 * fs : parseFloat(cs.lineHeight);
    const lines = Math.round(el.getBoundingClientRect().height / (lh || 1));
    if (cs.textAlign === 'justify' && text.length > 120)
      add('text-justified', ['1.4.8'], 'moderate', el, 'Texte justifié : les espaces irréguliers créent des « rivières » qui gênent la lecture (dyslexie).', 'text-align', 'justify');
    if (lines >= 2 && lh / fs < 1.3)
      add('line-height-tight', ['1.4.8'], 'moderate', el, `Interligne de ${(lh / fs).toFixed(2)} : les lignes se mélangent (recommandé : 1,5).`, 'line-height', cs.lineHeight);
    if (fs < 14 && text.length > 60)
      add('text-small', ['1.4.8'], 'moderate', el, `Texte de ${fs}px sur un long passage (recommandé : 16px au moins).`, 'font-size', cs.fontSize);
    const letters = text.replace(/[^A-Za-zÀ-ÿ]/g, '');
    if (letters.length > 40 && (cs.textTransform === 'uppercase' || letters === letters.toUpperCase()))
      add('text-all-caps', ['1.4.8'], 'minor', el, 'Long passage en majuscules : les mots perdent leur forme, plus dur à lire.', 'text-transform', cs.textTransform);
  }
  return out;
}"""

JS_PLAIN = r"""() => {
  // Passages that are hard to read: long sentences, long blocks. Measured only; nothing here changes the page.
  const visible = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const src = (el) => el.closest('[data-src]')?.getAttribute('data-src') || null;
  const out = []; const seen = new Set();
  for (const el of document.querySelectorAll('p, li, label, small, dd, blockquote, figcaption')) {
    if (!visible(el)) continue;
    const text = (el.innerText || '').replace(/\s+/g, ' ').trim();
    if (text.length < 60 || seen.has(text)) continue; seen.add(text);
    const sentences = text.split(/(?<=[.!?؟])\s+/).filter(x => x.trim());
    const words = (t) => t.split(/\s+/).filter(Boolean).length;
    const longest = Math.max(...sentences.map(words));
    const total = words(text);
    if (longest > 25 || total > 80)
      out.push({ data_src: src(el), text: text.slice(0, 900), words: total, sentences: sentences.length, longest_sentence: longest });
  }
  const scope = document.querySelector('main, [role=main]') || document.body;
  const actions = Array.from(scope.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, [role=button]')).filter(visible).length;
  return { passages: out.slice(0, 12), actions };
}"""

JS_BYPASS = r"""() => {
  const main = document.querySelector('main, [role=main], h1');
  const skip = Array.from(document.querySelectorAll('a[href^="#"]')).slice(0, 3)
    .some(a => /contenu|content|main|aller|skip|المحتوى/i.test(a.innerText + ' ' + (a.getAttribute('aria-label') || '')));
  return { has_main: !!main, skip_link: skip };
}"""

JS_FOCUSED = """() => { const el = document.activeElement;
  if (!el || el === document.body) return null;
  if (!el.dataset.a11yId) el.dataset.a11yId = Math.random().toString(36).slice(2, 9);
  const r = el.getBoundingClientRect(), s = getComputedStyle(el);
  const visible = (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== 'none';
  return { id: el.dataset.a11yId, tag: el.tagName.toLowerCase(), data_src: el.closest('[data-src]')?.getAttribute('data-src') || null,
           text: (el.innerText || el.value || '').trim().slice(0, 60), focus_visible: visible,
           in_main: !!el.closest('main, [role=main]'),
           rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)] }; }"""

JS_UNREACHABLE = """() => Array.from(document.querySelectorAll('body *')).filter(el => {
    const s = getComputedStyle(el);
    if (s.cursor !== 'pointer' || s.visibility === 'hidden' || s.display === 'none') return false;
    if (el.matches('a[href],button,input,select,textarea,summary,label,[tabindex]')) return false;
    if (el.closest('a[href],button,label,[tabindex]')) return false;
    if (el.parentElement && getComputedStyle(el.parentElement).cursor === 'pointer'
        && !el.parentElement.matches('a[href],button,label,[tabindex]')) return false;  // report outermost only
    return el.innerText.trim().length > 0;
  }).map(el => ({ tag: el.tagName.toLowerCase(), text: el.innerText.trim().slice(0, 60),
                  data_src: el.closest('[data-src]')?.getAttribute('data-src') || null }))"""


def wcag_from_tags(tags: list[str]) -> list[str]:
    """axe tag 'wcag111' -> '1.1.1'."""
    out = []
    for t in tags:
        m = re.fullmatch(r"wcag(\d)(\d)(\d+)", t)
        if m:
            out.append(".".join(m.groups()))
    return out


def lang_issues(info: dict[str, Any]) -> list[dict[str, Any]]:
    """Checks axe does not make: the declared language and direction must match the content."""
    issues = []
    want = info["content_lang"]   # 'ar', 'fr', 'en', or None when the text is too short to tell
    lang = (info["lang"] or "").lower()
    names = {"ar": "Arabic", "fr": "French", "en": "English"}
    if want and not lang.startswith(want):
        issues.append({"rule": "lang-mismatch", "impact": "serious", "wcag": ["3.1.1"],
                       "message": f'Content declared lang="{info["lang"]}" but it is {names[want]}: '
                                  "screen readers read it with the wrong voice.",
                       "data_src": info["main_src"]})
    if want == "ar" and info["dir"] != "rtl":
        issues.append({"rule": "dir-missing", "impact": "moderate", "wcag": ["1.3.2"],
                       "message": 'Arabic content without dir="rtl": right-to-left only comes from CSS, '
                                  "not from the document semantics.", "data_src": info["main_src"]})
    return issues


async def tab_walk(page: Page, max_tabs: int = 40) -> list[dict[str, Any]]:
    await page.evaluate("() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); }")
    seen, stops = set(), []
    for _ in range(max_tabs):
        await page.keyboard.press("Tab")
        f = await page.evaluate(JS_FOCUSED)
        if not f or f["id"] in seen:
            break
        seen.add(f["id"])
        try:
            spoken = (await page.locator(":focus").aria_snapshot(timeout=1000)).splitlines()[0].lstrip("- ")
        except Exception:
            spoken = ""
        f["announced"] = spoken
        stops.append(f)
    return stops


async def perceive_page(page: Page, base_url: str, spec: dict[str, Any], prefix: str = "",
                        wait: Literal["load", "domcontentloaded", "networkidle", "commit"] = "networkidle") -> dict[str, Any]:
    t0 = time.time()
    url = base_url.rstrip("/") + spec["path"]
    await page.goto(url, wait_until=wait)
    shot = REPORTS / f"{prefix}{spec['id']}.png"
    await page.screenshot(path=str(shot), full_page=True)
    aria = await page.locator("body").aria_snapshot()

    await page.add_script_tag(path=str(AXE))
    axe = await page.evaluate("() => axe.run(document, { resultTypes: ['violations'] })")
    violations = []
    for v in axe["violations"]:
        nodes = []
        for n in v["nodes"]:
            target = n["target"][0] if n["target"] and isinstance(n["target"][0], str) else None
            src = await page.evaluate(JS_NODE_SRC, target) if target else None
            node = {"target": target, "html": n["html"][:300], "data_src": src,
                    "summary": n.get("failureSummary", "")[:300]}
            if v["id"] == "color-contrast":
                d = (n.get("any") or [{}])[0].get("data") or {}
                node["contrast"] = {k: d.get(k) for k in ("fgColor", "bgColor", "contrastRatio", "expectedContrastRatio", "fontSize")}
            nodes.append(node)
        violations.append({"rule": v["id"], "impact": v["impact"], "help": v["help"],
                           "wcag": wcag_from_tags(v["tags"]), "help_url": v["helpUrl"], "nodes": nodes})

    info = await page.evaluate(JS_LANG)
    await page.emulate_media(reduced_motion="reduce")
    await page.goto(url, wait_until=wait)
    await page.wait_for_timeout(300)
    reading = await page.evaluate(JS_READING)
    bypass = await page.evaluate(JS_BYPASS)
    plain = await page.evaluate(JS_PLAIN)
    await page.emulate_media(reduced_motion="no-preference")
    await page.goto(url, wait_until=wait)
    tabs = await tab_walk(page)
    bypass["tabs_before_main"] = next((i for i, t in enumerate(tabs) if t.get("in_main")), len(tabs))
    if not bypass["skip_link"] and bypass["tabs_before_main"] > 15:
        reading.append({"rule": "bypass-blocks", "wcag": ["2.4.1"], "impact": "serious", "data_src": None, "classes": [],
                        "prop": None, "value": None, "text": "",
                        "message": f"{bypass['tabs_before_main']} arrêts Tab avant le contenu principal, sans lien d'évitement."})
    unreachable = await page.evaluate(JS_UNREACHABLE)
    result = {
        "id": spec["id"], "title": spec.get("title"), "url": url, "screenshot": shot.name,
        "lang": info, "lang_issues": lang_issues(info),
        "axe": {"version": axe["testEngine"]["version"], "violations": violations},
        "tab_order": tabs, "unreachable_clickables": unreachable,
        "reading_issues": reading, "bypass": bypass, "plain": plain,
        "aria_snapshot": aria, "duration_s": round(time.time() - t0, 2),
    }
    log("page", page=spec["id"], violations=len(violations), lang_issues=len(result["lang_issues"]),
        unreachable=len(unreachable), tab_stops=len(tabs), reading=len(reading), duration_s=result["duration_s"])
    return result


async def perceive(config: dict[str, Any], base_url: str | None = None, prefix: str = "") -> dict[str, Any]:
    t0 = time.time()
    base = base_url or config["base_url"]
    async with async_playwright() as pw:
        browser = await launch(pw)
        try:
            ctx = await browser.new_context(viewport={"width": 1100, "height": 900})
            pages = []
            for spec in config["pages"]:
                page = await ctx.new_page()
                pages.append(await perceive_page(page, base, spec, prefix))
                await page.close()
        finally:
            await browser.close()
    return {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "base_url": base,
            "duration_s": round(time.time() - t0, 2), "pages": pages}


def summary(scan: dict[str, Any]) -> str:
    lines = []
    for p in scan["pages"]:
        nodes = sum(len(v["nodes"]) for v in p["axe"]["violations"])
        lines.append(f"{p['id']:<12} axe: {len(p['axe']['violations'])} rules / {nodes} nodes · "
                     f"lang: {len(p['lang_issues'])} · unreachable clickables: {len(p['unreachable_clickables'])} · "
                     f"tab stops: {len(p['tab_order'])} ({sum(not t['focus_visible'] for t in p['tab_order'])} without visible focus)")
        for v in p["axe"]["violations"]:
            for n in v["nodes"]:
                lines.append(f"   [{v['impact']:<8}] {v['rule']:<22} WCAG {','.join(v['wcag']) or '-':<8} {n['data_src'] or '?'}")
        for i in p["lang_issues"]:
            lines.append(f"   [{i['impact']:<8}] {i['rule']:<22} WCAG {','.join(i['wcag']):<8} {i['data_src'] or '?'}")
        for u in p["unreachable_clickables"]:
            lines.append(f"   [critical] {'clickable-not-focusable':<22} WCAG 2.1.1    {u['data_src'] or '?'}  «{u['text']}»")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="PERCEIVE: scan the running app → reports/scan.json")
    ap.add_argument("--config", default=str(ROOT / "a11y.config.json"))
    ap.add_argument("--base-url")
    ap.add_argument("--out", default=str(REPORTS / "scan.json"))
    a = ap.parse_args()
    scan = asyncio.run(perceive(json.loads(Path(a.config).read_text(encoding="utf-8")), a.base_url))
    Path(a.out).write_text(json.dumps(scan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(summary(scan))
    print(f"\n→ {a.out}  ({scan['duration_s']} s)")


if __name__ == "__main__":
    main()
