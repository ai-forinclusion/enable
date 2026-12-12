"""REPORT: the draft PR body. Measured numbers only; never "compliant", "100%" or "certified".

Sections: before/after per page, one block per kept fix (who was blocked, WCAG, evidence, diff),
needs human (with the exact reason), not checked automatically, agent log in <details>.
"""
from __future__ import annotations

import json
from collections import Counter
from typing import Any

from . import REPORTS
from .models import Finding

WHO = {  # which persona this barrier blocks, in plain words
    "image-alt": "Personne aveugle (lecteur d'écran) : l'image n'est pas décrite",
    "label": "Personne aveugle : le champ est annoncé « zone de texte » sans nom",
    "select-name": "Personne aveugle : la liste est annoncée sans nom",
    "button-name": "Personne aveugle : le bouton est annoncé « bouton » sans nom",
    "clickable-not-focusable": "Personne au clavier seul ou aveugle : l'élément ne reçoit jamais le focus, l'action est impossible",
    "color-contrast": "Personne malvoyante : texte trop pâle pour être lu",
    "lang-mismatch": "Personne aveugle : le texte arabe est lu avec une voix française",
    "dir-missing": "Personne aveugle ou malvoyante : sens de lecture droite-à-gauche absent de la sémantique",
}
WCAG_NAMES = {"1.1.1": "Contenu non textuel", "1.3.1": "Information et relations", "1.3.2": "Ordre séquentiel logique",
              "1.4.3": "Contraste (minimum)", "2.1.1": "Clavier", "2.1.2": "Pas de piège au clavier",
              "3.1.1": "Langue de la page", "3.1.2": "Langue d'un passage", "4.1.2": "Nom, rôle et valeur"}
NOT_AUTOMATED = [
    ("1.1.1", "Pertinence des textes alternatifs proposés (relecture humaine)"),
    ("1.3.1", "Structure et relations au-delà des étiquettes de formulaire"),
    ("2.1.2", "Piège clavier dans la fenêtre « شروط الدفع » (parcours clavier par l'agent walker : M4, pas encore exécuté)"),
    ("2.4.3", "Ordre de focus cohérent sur toutes les pages (M4)"),
    ("2.4.7", "Focus visible jugé sur capture (auditor, M4)"),
    ("3.3.1 / 3.3.3", "Messages d'erreur compréhensibles et suggestions de correction"),
    ("1.4.10 / 1.4.4", "Reflow à 320 px et zoom 200 % (persona malvoyante, M4)"),
]


def counts(scan: dict[str, Any]) -> dict[str, dict[str, int]]:
    out = {}
    for p in scan["pages"]:
        imp = Counter(v["impact"] for v in p["axe"]["violations"] for _ in v["nodes"])
        out[p["id"]] = {"axe": sum(imp.values()), "critical": imp["critical"], "serious": imp["serious"],
                        "lang": len(p["lang_issues"]), "clickables": len(p["unreachable_clickables"]),
                        "tabs": len(p["tab_order"])}
    return out


def _cell(b: int, a: int, lower_is_better: bool = True) -> str:
    arrow = "" if a == b else (" ✅" if (a < b) == lower_is_better else " ⚠️")
    return f"{b} → **{a}**{arrow}"


def pr_body(before: dict[str, Any], verification: dict[str, Any], findings: list[Finding],
            log_path=REPORTS / "agent-log.jsonl", model: str | None = None) -> str:
    after = verification.get("after_scan") or before
    fx = {f.id: f for f in findings}
    cb, ca = counts(before), counts(after)
    units = verification["units"]
    kept = [u for u in units if u["status"] == "kept"]
    dropped = [u for u in units if u["status"] != "kept"]
    fixed_ids = {i for u in kept for i in u["finding_ids"]}
    tried_ids = {i for u in units for i in u["finding_ids"]}
    L: list[str] = []
    L += ["## ♿ A11y Agent — correctifs d'accessibilité vérifiés", "",
          f"**{len(fixed_ids)} problème(s) corrigé(s) et vérifié(s)** sur {len(findings)} détecté(s) automatiquement · "
          f"{len(findings) - len(fixed_ids)} laissé(s) à un humain · vérification en {verification['duration_s']} s "
          f"({verification['evaluations']} build(s) + re-scan).", "",
          "> Ces chiffres ne mesurent que ce que les outils automatiques savent tester. Conformité : **non déterminée, audit complet requis.**", "",
          "### Avant / après (mesuré)", "",
          "| Page | Erreurs axe | dont critiques | Langue / sens | Cliquables hors clavier | Arrêts Tab |",
          "|---|---|---|---|---|---|"]
    for pid in cb:
        b, a = cb[pid], ca.get(pid, cb[pid])
        L.append(f"| `{pid}` | {_cell(b['axe'], a['axe'])} | {_cell(b['critical'], a['critical'])} | {_cell(b['lang'], a['lang'])} | "
                 f"{_cell(b['clickables'], a['clickables'])} | {_cell(b['tabs'], a['tabs'], False)} |")
    L += ["", "_Parcours par persona (aveugle, clavier seul, malvoyant) : pas encore exécuté (M4)._", ""]

    L += [f"### ✅ Correctifs gardés ({len(kept)})", ""]
    for u in kept:
        fs = [fx[i] for i in u["finding_ids"] if i in fx]
        f0 = fs[0]
        wcag = sorted({w for f in fs for w in f.wcag})
        c = u["checks"]
        critic = c.get("critic", {})
        critic_txt = {"ok": "✅ approuvé", "not_run": "⚪ non exécuté (pas de clé API)"}.get(critic.get("status"), critic.get("status"))
        L += [f"#### `{u['file']}` — {', '.join(sorted({f.rule for f in fs}))}",
              f"- **Qui était bloqué :** {WHO.get(f0.rule, f0.help)}",
              f"- **WCAG :** {', '.join(f'{w} {WCAG_NAMES.get(w, '')}'.strip() for w in wcag)} · pages : {', '.join(f0.pages)}",
              f"- **Preuve :** avant, `{f0.rule}` sur `{f0.data.get('element_src') or f0.data_src}` ; après re-scan : "
              + ", ".join(f"`{i}` {'absent ✅' if g else 'toujours présent ❌'}" for i, g in (c.get("violation_gone") or {}).items()),
              f"- **Vérifications :** build {c.get('build', '?')} · aucune nouvelle erreur {c.get('no_new_violation', '?')} · "
              f"mise en page ±4 px {c.get('layout', '?')} · critique IA {critic_txt} · correcteur `{u['backend']}`",
              "", "```diff", u["diff"].rstrip(), "```", ""]

    needs = [f for f in findings if f.id not in fixed_ids]
    L += [f"### 👤 À traiter par un humain ({len(needs)})", ""]
    reason = {}
    for u in dropped:
        for i in u["finding_ids"]:
            reason[i] = f"correctif refusé par le vérificateur — {u['error']}"
    skipped = verification.get("skipped", {})
    for f in needs:
        why = reason.get(f.id) or skipped.get(f.id) or f.reason or ("pas de correctif proposé" if f.id not in tried_ids else "")
        L.append(f"- [ ] `{f.rule}` · `{f.file}:{f.line}` · WCAG {', '.join(f.wcag)} — {why}")
    L += ["", "### 🔍 Non vérifié automatiquement", ""]
    L += [f"- **{c}** — {t}" for c, t in NOT_AUTOMATED]
    L += ["", "<details><summary>Journal de l'agent</summary>", "", "```"]
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines()[-60:]:
            r = json.loads(line)
            extra = {k: v for k, v in r.items() if k not in ("t", "agent", "event")}
            L.append(f"{r['agent']:<12} {r['event']:<18} {json.dumps(extra, ensure_ascii=False)[:160]}")
    L += ["```", "</details>", "",
          f"<sub>A11y Agent · Playwright + axe-core · garde-fous Babel · vérificateur séparé"
          f"{f' · {model}' if model else ' · sans LLM (règles déterministes)'}. Rien n'est fusionné automatiquement.</sub>"]
    return "\n".join(L)
