"""Read-only scan of real public pages: axe-core, language, Tab walk. No fix, no form submitted.

    python -m a11y_agent.scan_url https://example.org/page [more urls] → reports/real-scan.json + real-scan.md
Only measured numbers; automated checks cover part of WCAG, so "0" never means "accessible".
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
import time
from collections import Counter
from typing import Any

from playwright.async_api import async_playwright

from . import REPORTS
from .browser import SRC_HELPER, launch
from .perceiver import perceive_page
from .reporter import READING_FR


def _slug(url: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", url.lower().split("//", 1)[-1]).strip("-")[:40]


async def scan(urls: list[str]) -> list[dict[str, Any]]:
    out = []
    async with async_playwright() as pw:
        b = await launch(pw)
        try:
            # bypass_csp: sites with a strict Content-Security-Policy (facebook.com…) refuse the injected axe-core script
            ctx = await b.new_context(viewport={"width": 1280, "height": 900}, locale="fr-FR", bypass_csp=True)
            await ctx.add_init_script(SRC_HELPER)
            for url in urls:
                page = await ctx.new_page()
                page.set_default_timeout(45_000)
                try:
                    r = await perceive_page(page, url, {"id": "real-" + _slug(url), "path": ""}, wait="load")
                    out.append(r)
                except Exception as e:   # unreachable site, timeout: say so
                    out.append({"url": url, "error": f"{type(e).__name__}: {str(e)[:200]}"})
                finally:
                    await page.close()
        finally:
            await b.close()
    return out


def report(pages: list[dict[str, Any]]) -> str:
    L = [f"# Scan automatique de pages publiques réelles ({time.strftime('%Y-%m-%d')})", "",
         "> Lecture seule : aucune donnée saisie, aucun formulaire envoyé. Tests automatiques (axe-core + parcours Tab) :",
         "> ils couvrent une partie des critères WCAG seulement ; un résultat bas ne veut pas dire « accessible ».", ""]
    for p in pages:
        L.append(f"## {p['url']}")
        if p.get("error"):
            L += ["", f"⚠️ non mesuré : {p['error']}", ""]
            continue
        if not p["tab_order"]:   # firewalls / maintenance pages answer 200 with a near-empty page
            L += ["", "⚠️ **probablement pas la vraie page** : aucun élément atteignable au clavier "
                      "(pare-feu anti-robot, maintenance ou page vide). Vérifier la capture "
                      f"`{p.get('screenshot')}` avant de citer ces chiffres.", ""]
        vs = p["axe"]["violations"]
        imp: Counter[str] = Counter()
        for v in vs:
            imp[v["impact"]] += len(v["nodes"])
        by_rule = {v["rule"]: len(v["nodes"]) for v in vs}
        tabs = p["tab_order"]
        L += ["", f"- Violations axe-core : **{sum(imp.values())} éléments** sur {len(vs)} règles "
                  f"(critiques {imp['critical']}, graves {imp['serious']}, modérées {imp['moderate']}, mineures {imp['minor']})",
              f"- Images sans texte alternatif : **{by_rule.get('image-alt', 0)}**",
              f"- Champs de formulaire sans nom accessible : **{by_rule.get('label', 0) + by_rule.get('select-name', 0)}**",
              f"- Liens / boutons sans nom : **{by_rule.get('link-name', 0) + by_rule.get('button-name', 0)}**",
              f"- Textes au contraste insuffisant : **{by_rule.get('color-contrast', 0)}**",
              f"- Éléments cliquables inatteignables au clavier : **{len(p['unreachable_clickables'])}**",
              f"- Arrêts Tab (40 max) : {len(tabs)}, dont **{sum(1 for t in tabs if not t.get('focus_visible', True))}** sans focus visible",
              f"- Langue déclarée : `{p['lang'].get('html_lang') or '—'}` · langue du contenu estimée : `{p['lang'].get('content_lang')}`"
              f" · problèmes de langue/direction : {len(p['lang_issues'])}",
              "- Attention / dyslexie (animations réduites demandées) : "
              + (", ".join(f"{n} × {READING_FR.get(r, r)}" for r, n in Counter(x["rule"] for x in p.get("reading_issues", [])).items()) or "aucune gêne mesurée")
              + (f" · lien d'évitement : {'oui' if p.get('bypass', {}).get('skip_link') else 'non'}" if p.get("bypass") else ""), "",
              "| Règle | Impact | Éléments |", "|---|---|---|"]
        L += [f"| `{v['rule']}` | {v['impact']} | {len(v['nodes'])} |" for v in sorted(vs, key=lambda v: -len(v["nodes"]))]
        L.append("")
    return "\n".join(L)


def main() -> None:
    urls = sys.argv[1:]
    if not urls:
        sys.exit("usage: python -m a11y_agent.scan_url URL [URL…]")
    pages = asyncio.run(scan(urls))
    REPORTS.mkdir(exist_ok=True)
    slim = [{k: v for k, v in p.items() if k != "aria_snapshot"} for p in pages]
    (REPORTS / "real-scan.json").write_text(json.dumps(slim, ensure_ascii=False, indent=2), encoding="utf-8")
    md = report(pages)
    (REPORTS / "real-scan.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
