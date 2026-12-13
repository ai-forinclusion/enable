"""REPORT: the draft PR body. Measured numbers only; never "compliant", "100%" or "certified".

Sections: before/after per page, one block per kept fix (who was blocked, WCAG, evidence, diff),
needs human (with the exact reason), not checked automatically, agent log in <details>.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from typing import Any

from . import REPORTS
from .models import Finding
from .narrator import report_lines as amira_lines
from .simplifier import report_lines as simplify_lines
from .triage import report_lines as triage_lines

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
    ("2.4.3", "Ordre de focus cohérent au-delà des parcours testés"),
    ("2.4.7", "Focus visible (jugé par l'auditor vision seulement si une clé API est configurée)"),
    ("3.3.1 / 3.3.3", "Messages d'erreur compréhensibles et suggestions de correction"),
    ("1.4.4", "Agrandissement du texte à 200 % sur toutes les pages (seul le parcours testé l'est, à 320 px)"),
]



def _where(f: Any) -> str:
    """Where a finding is: file:line when located, else the element's markup (cut), else its pages."""
    if f.file:
        return f"`{f.file}:{f.line}`"
    html = " ".join((getattr(f, "element_html", None) or "").split())
    if html:
        return "`" + (html[:70] + "…" if len(html) > 70 else html).replace("`", "'") + "` (page " + ", ".join(f.pages) + ")"
    return "page " + ", ".join(f.pages)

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


PERSONA_FR = {"blind": "Aveugle (lecteur d'écran)", "keyboard": "Clavier seul", "low_vision": "Malvoyant (200 %, 320 px)",
              "attention": "Attention / dyslexie (animations réduites)"}


READING_FR = {"motion-ignores-reduce": "animation en boucle", "text-justified": "texte justifié",
              "line-height-tight": "interligne serré", "text-small": "texte trop petit", "text-all-caps": "majuscules",
              "bypass-blocks": "trop d'étapes avant le contenu"}


def _short(t: str, n: int = 110) -> str:
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def persona_table(before: dict[str, Any], after: dict[str, Any] | None) -> list[str]:
    bw = {(w["page"], w["persona"]): w for w in before.get("walks", [])}
    aw = {(w["page"], w["persona"]): w for w in (after or {}).get("walks", [])}
    if not bw:
        return ["_Parcours par persona : non exécuté._", ""]
    L = ["### 🧑‍🦯 La vraie tâche, par persona (clavier seul)", "",
         *(["| Page | Persona | Avant | Après |", "|---|---|---|---|"] if after is not None else
           ["| Page | Persona | Résultat |", "|---|---|---|"])]
    def cell(w):
        if not w:
            return "non exécuté"
        if w.get("error"):
            return f"⚠️ erreur : {w['error'][:60]}"
        ok = "✅ réussie" if w["success"] else "❌ bloquée"
        extra = "" if not w["success"] or w["persona"] != "blind" else (" · confirmation annoncée" if w["announced"] else " · confirmation NON annoncée")
        if w["persona"] == "attention":
            n = len(w.get("distractions") or [])
            kinds = sorted({READING_FR.get(d["rule"], d["rule"]) for d in w.get("distractions") or []})
            extra = f" · {n} gêne(s) : {', '.join(kinds)}" if n else " · aucune gêne mesurée"
        block = ("" if w["success"] else f" — {w['blocked']}" if w.get("blocked")
                 else f" — {_short(w['findings'][0]['message'])}" if w["findings"] else "")
        return f"{ok} ({w['steps']} touches{', ' + w['driver'] if w['driver'] != 'scripted' else ''}){extra}{block}" + (f" · _{w['note']}_" if w.get("note") else "")
    for k, w in bw.items():
        L.append(f"| `{k[0]}` | {PERSONA_FR.get(k[1], k[1])} | {cell(w)} |" + (f" {cell(aw.get(k))} |" if after is not None else ""))
    drivers = {w["driver"] for w in bw.values()}
    L += ["", f"_Pilote des parcours : {', '.join(sorted(drivers))} "
              f"({'agent LLM qui choisit chaque touche' if 'llm' in drivers else 'rejeu déterministe des étapes, sans LLM'}). "
              "La réussite est vérifiée par le code (texte de confirmation), jamais par le modèle._", ""]
    return L


def voice_preview(before: dict[str, Any], after: dict[str, Any]) -> str:
    """HTML page that reads the blind persona's path aloud, before and after, in the page language."""
    import html as h
    lang_of = {p["id"]: p["lang"]["content_lang"] for p in before["pages"]}
    bw = {w["page"]: w for w in before.get("walks", []) if w["persona"] == "blind"}
    aw = {w["page"]: w for w in after.get("walks", []) if w["persona"] == "blind"}
    data, sections = {}, []
    for pid, w in bw.items():
        a = aw.get(pid, {})
        data[pid] = {"lang": lang_of.get(pid, "fr"), "before": w["spoken"], "after": a.get("spoken", [])}
        def ol(xs: list[str], mark_unnamed: bool) -> str:
            # an announcement without a quoted name ("textbox") is what a nameless control sounds like
            return "".join(f'<li class="{"bad" if mark_unnamed and chr(34) not in (x or "") else ""}">{h.escape(x or "(silence)")}</li>' for x in xs)
        story = (before.get("amira") or {}).get(pid)
        if story:
            data[pid]["amira_fr"], data[pid]["amira_ar"] = [story["fr"]], [story["derja"]]
        amira = "" if not story else (f'<div class="amira"><h3>🎙️ Amira raconte</h3><p>{h.escape(story["fr"])}</p>'
                                      f'<p dir="rtl" lang="ar">{h.escape(story["derja"])}</p>'
                                      f'<button onclick="speak(\'{pid}\',\'amira_fr\',\'fr\')">▶ En français</button> '
                                      f'<button onclick="speak(\'{pid}\',\'amira_ar\',\'ar\')">▶ بالدارجة</button></div>')
        sections.append(f"""<section><h2>{h.escape(pid)} <small>langue {data[pid]['lang']}</small></h2>
<div class="cols"><div><h3>Avant — {'réussie' if w['success'] else 'bloquée'}</h3>
<button onclick="speak('{pid}','before')">▶ Écouter avant</button><ol>{ol(w['spoken'], True)}</ol></div>
<div><h3>Après — {'réussie' if a.get('success') else 'bloquée'}{' · confirmation annoncée' if a.get('announced') else ''}</h3>
<button onclick="speak('{pid}','after')">▶ Écouter après</button><ol>{ol(a.get('spoken', []), False)}</ol></div></div>{amira}</section>""")
    import json as j
    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>A11y Agent — aperçu vocal</title>
<style>body{{font-family:system-ui,Segoe UI,Arial;margin:0;background:#f4f6f8;color:#16212a}}header{{background:#14213d;color:#fff;padding:18px 28px}}
main{{max-width:1000px;margin:auto;padding:20px}}section{{background:#fff;border-radius:12px;padding:16px 22px;margin-bottom:16px}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}li.bad{{color:#b3261e}}.amira{{margin-top:14px;padding:12px 16px;background:#fff7e6;border-radius:10px}}button{{font:inherit;padding:8px 14px;border:0;border-radius:8px;background:#14213d;color:#fff;cursor:pointer}}
button:focus-visible{{outline:3px solid #fca311;outline-offset:2px}}</style></head><body>
<header><h1>🔊 Ce qu'entend une personne aveugle, touche Tab par touche Tab</h1><p>Annonces relevées par l'agent dans l'arbre d'accessibilité (avant / après correctifs). Synthèse vocale du navigateur, dans la langue de la page.</p></header>
<main>{''.join(sections)}</main><script>
const D={j.dumps(data, ensure_ascii=False)};
function speak(p,k,lang){{speechSynthesis.cancel();const L=(lang||D[p].lang)==='ar'?'ar':'fr';const v=speechSynthesis.getVoices().find(x=>x.lang.toLowerCase().startsWith(L));
for(const t of D[p][k]){{const u=new SpeechSynthesisUtterance(t||'…');u.lang=L==='ar'?'ar-SA':'fr-FR';if(v)u.voice=v;speechSynthesis.speak(u);}}}}
</script></body></html>"""


def pr_body(before: dict[str, Any], verification: dict[str, Any], findings: list[Finding],
            log_path=REPORTS / "agent-log.jsonl", model: str | None = None, pass2: list[str] | None = None,
            license_note: str | None = None, statement: bool = True) -> str:
    if verification.get("mode") == "report_only":
        return report_only_body(before, findings, log_path, license_note)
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
    L += [""] + persona_table(before, after) + triage_lines(before.get("triage"), findings)

    L += [f"### ✅ Correctifs gardés ({len(kept)})", ""]
    for u in kept:
        fs = [fx[i] for i in u["finding_ids"] if i in fx]
        f0 = fs[0]
        wcag = sorted({w for f in fs for w in f.wcag})
        c = u["checks"]
        critic = c.get("critic", {})
        critic_txt = {"ok": "✅ approuvé", "not_run": "⚪ non exécuté (pas de clé API)", "unavailable": f"⚠️ indisponible ({str(critic.get('reason', ''))[:80]}), correctif par règle gardé sur les seules mesures"}.get(critic.get("status"), critic.get("status"))
        L += [f"#### `{u['file']}` — {', '.join(sorted({f.rule for f in fs}))}",
              f"- **Qui était bloqué :** {WHO.get(f0.rule, f0.help)}",
              "- **WCAG :** " + ", ".join((w + " " + WCAG_NAMES.get(w, "")).strip() for w in wcag) + " · pages : " + ", ".join(f0.pages),
              f"- **Preuve :** avant, `{f0.rule}` sur `{f0.data.get('element_src') or f0.data_src}` ; après re-scan : "
              + ", ".join(f"`{i}` {'absent ✅' if g else 'toujours présent ❌'}" for i, g in (c.get("violation_gone") or {}).items()),
              f"- **Vérifications :** build {c.get('build', '?')} · aucune nouvelle erreur {c.get('no_new_violation', '?')} · "
              f"mise en page ±4 px {c.get('layout', '?')} · critique IA {critic_txt} · correcteur `{u['backend']}`",
              ] + (["- **Découvert en 2e passe :** cette étape n'était atteignable qu'après les premiers correctifs."] if set(u["finding_ids"]) & set(pass2 or []) else []) + [
              "", "```diff", u["diff"].rstrip(), "```", ""]

    other = set(verification.get("resolved_by_other_fix", []))
    if other:
        L += ["### ♻️ Résolus par un autre correctif", ""]
        for f in findings:
            if f.id in other:
                L.append(f"- `{f.rule}` · {_where(f)} (WCAG {', '.join(f.wcag)}) — {f.help} → absent au re-parcours.")
        L.append("")
    needs = [f for f in findings if f.id not in fixed_ids and f.id not in other]
    L += [f"### 👤 À traiter par un humain ({len(needs)})", ""]
    reason = {}
    for u in dropped:
        for i in u["finding_ids"]:
            reason[i] = f"correctif refusé par le vérificateur — {u['error']}"
    skipped = verification.get("skipped", {})
    for f in needs:
        why = reason.get(f.id) or skipped.get(f.id) or f.reason or ("pas de correctif proposé" if f.id not in tried_ids else "")
        L.append(f"- [ ] `{f.rule}` · {_where(f)} · WCAG {', '.join(f.wcag)} — {why}")
    ev = os.environ.get("A11Y_EVIDENCE_URL", "").rstrip("/")   # set by CI: where reports/ is committed on the fix branch
    link = (lambda f, t: f"[{t}]({ev}/{f})") if ev else (lambda f, t: f"{t} : `reports/{f}`")
    stmt = (link("statement.md", "Brouillon de déclaration d'accessibilité (RGAA + tableau ACR)") if statement
            else "Brouillon de déclaration : licence Team")
    shot = next((p["id"] for p in before.get("pages", []) if (REPORTS / f"after-{p['id']}.png").exists()),
                (before.get("pages") or [{"id": "page"}])[0]["id"])
    L += ["", f"📄 {stmt} · "
          f"🔊 {link('voice-preview.html', 'aperçu vocal (à télécharger et ouvrir)')} · "
          f"🖼️ captures `{shot}` {link(shot + '.png', 'avant')} / {link('after-' + shot + '.png', 'après')}", "",
          ] + amira_lines(before.get("amira")) + simplify_lines(before.get("simplify")) + ["### 🔍 Non vérifié automatiquement", ""]
    audit = before.get("audit") or {}
    if audit.get("status") != "ok":   # honesty rule: a step that failed or did not run says so
        L.append(f"- **Auditeur vision (qualité des alt, focus visible, ordre RTL)** — non exécuté ({audit.get('status', 'absent')}) : "
                 f"{str(audit.get('reason') or 'pas de clé API')[:200]}")
    L += [f"- **{c}** — {t}" for c, t in NOT_AUTOMATED]
    L += ["", "<details><summary>Journal de l'agent</summary>", "", "```"]
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines()[-60:]:
            r = json.loads(line)
            extra = {k: v for k, v in r.items() if k not in ("t", "agent", "event")}
            L.append(f"{r['agent']:<12} {r['event']:<18} {json.dumps(extra, ensure_ascii=False)[:160]}")
    L += ["```", "</details>", "",
          f"<sub>A11y Agent · Playwright + axe-core · garde-fous Babel · vérificateur séparé"
          f"{f' · {model}' if model else ' · sans LLM (règles déterministes)'}. Rien n'est fusionné automatiquement."
          f"{f' · {license_note}' if license_note else ''}</sub>"]
    return "\n".join(L)


def report_only_body(before: dict[str, Any], findings: list[Finding], log_path, license_note: str | None) -> str:
    """Free plan: what blocks each persona and where in the code, no code proposed."""
    cb = counts(before)
    L = ["## ♿ A11y Agent — rapport des barrières", "",
         f"**{len(findings)} problème(s) détecté(s) automatiquement**, localisés dans le code quand c'est possible. "
         "Aucun correctif proposé dans ce plan.", "",
         f"> {license_note or 'Plan gratuit.'}", "",
         "> Ces chiffres ne mesurent que ce que les outils automatiques savent tester. Conformité : **non déterminée, audit complet requis.**", "",
         "### Mesures", "", "| Page | Erreurs axe | dont critiques | Langue / sens | Cliquables hors clavier | Arrêts Tab |",
         "|---|---|---|---|---|---|"]
    for pid, b in cb.items():
        L.append(f"| `{pid}` | {b['axe']} | {b['critical']} | {b['lang']} | {b['clickables']} | {b['tabs']} |")
    L += [""] + persona_table(before, None) + triage_lines(before.get("triage"), findings)
    L += [f"### 📍 Barrières et emplacement ({len(findings)})", ""]
    for f in findings:
        where = f"`{f.file}:{f.line}`" if f.file else "emplacement non trouvé"
        L.append(f"- **{f.rule}** · WCAG {', '.join(f.wcag)} · {where} — {WHO.get(f.rule, f.help or '')}")
    L += [""] + amira_lines(before.get("amira")) + simplify_lines(before.get("simplify")) + ["### 🔍 Non vérifié automatiquement", ""]
    L += [f"- **{c}** — {t}" for c, t in NOT_AUTOMATED]
    L += ["", "<sub>A11y Agent · Playwright + axe-core · parcours clavier par persona. Rien n'est modifié dans votre code.</sub>"]
    return "\n".join(L)
