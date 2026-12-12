"""Accessibility statement DRAFT: RGAA structure (French) + an ACR-style table for WCAG 2.1 A/AA.

Rules: conformance is "non déterminée, audit complet requis". A criterion is only ever
"défaut détecté" (measured), "aucun défaut détecté par les tests automatiques" (which is NOT a
conformance claim) or "non évalué". The word "conforme" is never used as a verdict.
"""
from __future__ import annotations

import time
from typing import Any

from .models import Finding
from .verifier import still_there

WCAG21 = [
    ("1.1.1", "A", "Contenu non textuel"), ("1.2.1", "A", "Contenu seulement audio ou vidéo (pré-enregistré)"),
    ("1.2.2", "A", "Sous-titres (pré-enregistrés)"), ("1.2.3", "A", "Audio-description ou version de remplacement"),
    ("1.2.4", "AA", "Sous-titres (en direct)"), ("1.2.5", "AA", "Audio-description (pré-enregistrée)"),
    ("1.3.1", "A", "Information et relations"), ("1.3.2", "A", "Ordre séquentiel logique"),
    ("1.3.3", "A", "Caractéristiques sensorielles"), ("1.3.4", "AA", "Orientation"),
    ("1.3.5", "AA", "Identifier la finalité de la saisie"), ("1.4.1", "A", "Utilisation de la couleur"),
    ("1.4.2", "A", "Contrôle du son"), ("1.4.3", "AA", "Contraste (minimum)"), ("1.4.4", "AA", "Redimensionnement du texte"),
    ("1.4.5", "AA", "Texte sous forme d'image"), ("1.4.10", "AA", "Redistribution"),
    ("1.4.11", "AA", "Contraste du contenu non textuel"), ("1.4.12", "AA", "Espacement du texte"),
    ("1.4.13", "AA", "Contenu au survol ou au focus"), ("2.1.1", "A", "Clavier"), ("2.1.2", "A", "Pas de piège au clavier"),
    ("2.1.4", "A", "Raccourcis clavier utilisant des caractères"), ("2.2.1", "A", "Réglage du délai"),
    ("2.2.2", "A", "Mettre en pause, arrêter, masquer"), ("2.3.1", "A", "Pas plus de trois flashs"),
    ("2.4.1", "A", "Contourner des blocs"), ("2.4.2", "A", "Titre de page"), ("2.4.3", "A", "Parcours du focus"),
    ("2.4.4", "A", "Fonction du lien (selon le contexte)"), ("2.4.5", "AA", "Accès multiples"),
    ("2.4.6", "AA", "En-têtes et étiquettes"), ("2.4.7", "AA", "Visibilité du focus"),
    ("2.5.1", "A", "Gestes pour le contrôle du pointeur"), ("2.5.2", "A", "Annulation de l'action du pointeur"),
    ("2.5.3", "A", "Étiquette dans le nom"), ("2.5.4", "A", "Activation par le mouvement"),
    ("3.1.1", "A", "Langue de la page"), ("3.1.2", "AA", "Langue d'un passage"), ("3.2.1", "A", "Au focus"),
    ("3.2.2", "A", "À la saisie"), ("3.2.3", "AA", "Navigation cohérente"), ("3.2.4", "AA", "Identification cohérente"),
    ("3.3.1", "A", "Identification des erreurs"), ("3.3.2", "A", "Étiquettes ou instructions"),
    ("3.3.3", "AA", "Suggestion après une erreur"), ("3.3.4", "AA", "Prévention des erreurs (juridiques, financières, de données)"),
    ("4.1.1", "A", "Analyse syntaxique"), ("4.1.2", "A", "Nom, rôle et valeur"), ("4.1.3", "AA", "Messages d'état"),
]
# What our automated tools actually exercise (partially: a test can only find failures).
TESTED_BY = {
    "1.1.1": "axe-core (alt présent)", "1.3.1": "axe-core", "1.3.2": "contrôle dir/RTL", "1.3.5": "axe-core (autocomplete)",
    "1.4.3": "axe-core (contraste calculé)", "1.4.10": "parcours malvoyant à 320 px", "1.4.12": "axe-core",
    "2.1.1": "parcours clavier des 3 personas", "2.1.2": "sonde de piège clavier", "2.4.2": "axe-core",
    "2.4.4": "axe-core", "3.1.1": "axe-core + contrôle langue du contenu", "3.1.2": "contrôle langue du contenu",
    "4.1.2": "axe-core + parcours lecteur d'écran", "4.1.3": "parcours lecteur d'écran (message annoncé ?)",
}
AUDITOR = {"2.4.7": "auditor vision", "2.4.3": "auditor vision (ordre RTL)"}


def statement(before: dict[str, Any], after: dict[str, Any], findings: list[Finding], verification: dict[str, Any],
              model: str | None) -> str:
    cfg_pages = [p["id"] for p in before["pages"]]
    remaining = [f for f in findings if still_there(f, after, {"app_dir": "demo-app"})]
    failing = {w for f in remaining for w in f.wcag}
    audit_ran = (before.get("audit") or {}).get("status") == "ok"
    tested = dict(TESTED_BY, **(AUDITOR if audit_ran else {}))
    rows = []
    for cid, level, name in WCAG21:
        if cid in failing:
            st = "❌ Défaut détecté"
        elif cid in tested:
            st = "⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité)"
        else:
            st = "— Non évalué"
        rows.append(f"| {cid} | {level} | {name} | {st} | {tested.get(cid, '—')} |")
    date = time.strftime("%Y-%m-%d")
    L = [
        "# Déclaration d'accessibilité — BROUILLON généré automatiquement", "",
        f"> ⚠️ Projet produit par A11y Agent le {date}. Sans valeur officielle tant qu'un auditeur humain n'a pas "
        "évalué l'ensemble des critères et validé les textes proposés par l'IA.", "",
        "## État de conformité", "",
        "**Non déterminé — audit complet requis.** Les tests automatiques ne couvrent qu'une partie des critères "
        f"(RGAA 4.1 / WCAG 2.1 niveau AA). Pages testées : {', '.join(cfg_pages)}.", "",
        "## Résultats des tests automatiques (après correctifs vérifiés)", "",
        f"- Critères WCAG 2.1 A/AA exercés par un test automatique : **{len(tested)} sur {len(WCAG21)}**.",
        f"- Critères avec un défaut encore détecté : **{len(failing & set(c for c, _, _ in WCAG21))}**.",
        f"- Critères non évalués : **{sum(1 for c, _, _ in WCAG21 if c not in tested and c not in failing)}** (à évaluer par un auditeur).",
        f"- Correctifs vérifiés dans cette PR : {sum(1 for u in verification['units'] if u['status'] == 'kept')}.", "",
        "## Contenus non accessibles (défauts encore détectés)", ""]
    L += [f"- **{', '.join(f.wcag)}** — `{f.file}:{f.line}` : {f.help}" for f in remaining] or ["- Aucun parmi les tests automatiques exécutés (cela ne vaut pas conformité)."]
    L += ["", "## Tableau de conformité (format ACR / VPAT — WCAG 2.1 A et AA)", "",
          "| Critère | Niveau | Intitulé | Résultat | Mesuré par |", "|---|---|---|---|---|", *rows, "",
          "## Établissement de cette déclaration", "",
          "- Technologies : HTML, CSS, JavaScript (React).",
          "- Environnement de test : Chromium (Playwright) ; arbre d'accessibilité comme NVDA/JAWS ; parcours au clavier seul ; "
          "persona malvoyante à 320 px, échelle 2.",
          f"- Outils : axe-core, A11y Agent (perceiver, walker, verifier){f', modèle {model}' if model else ' — sans LLM pour cette exécution'}.",
          "", "## Retour d'information et contact", "", "_À compléter par l'organisme (adresse, formulaire, délai de réponse)._", "",
          "## Voies de recours", "", "_À compléter selon la juridiction (ex. France : Défenseur des droits)._", ""]
    return "\n".join(L)
