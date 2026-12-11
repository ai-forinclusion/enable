# Déclaration d'accessibilité — BROUILLON

> ⚠️ Projet généré par **A11y Agent** le 2026-12-11. Il n'a **aucune valeur** de déclaration officielle tant qu'un auditeur humain n'a pas évalué les 95 autres critères RGAA et validé les textes proposés par l'IA.

**Site :** demo-site · **Référentiel :** RGAA 4.1 (WCAG 2.1 AA / EN 301 549) · **Parcours testé :** S'inscrire à l'université / التسجيل في الجامعة

## État de conformité

Non déterminé. Sur les **11 critères mesurés automatiquement**, 10 sont respectés et 1 ne le sont pas. 95 critères restent à auditer.

## Critères mesurés

| Critère | Intitulé | Avant | Après | Mesure |
|---|---|---|---|---|
| 1.1 | Chaque image porteuse d'information a-t-elle une alternative textuelle ? | ❌ NC | ✅ C | axe image-alt, svg-img-alt, role-img-alt |
| 3.2 | Le contraste entre la couleur du texte et son arrière-plan est-il suffisant ? | ❌ NC | ❌ NC | axe color-contrast |
| 7.1 | Chaque script est-il compatible avec les technologies d'assistance ? | ❌ NC | ✅ C | tâche réelle + éléments cliquables non exposés + axe aria-* |
| 7.3 | Chaque script est-il contrôlable par le clavier et par tout dispositif de pointage ? | ❌ NC | ✅ C | tâche réalisée au clavier seul (Tab, Entrée, Espace) |
| 7.5 | Les messages de statut sont-ils correctement restitués par les technologies d'assistance ? | ❌ NC | ✅ C | confirmation dans une zone role="status"/aria-live |
| 8.3 | Dans chaque page web, la langue par défaut est-elle présente ? | ❌ NC | ✅ C | axe html-has-lang + contrôle AR/FR |
| 8.4 | La langue par défaut est-elle pertinente ? | ❌ NC | ✅ C | axe html-lang-valid + détection arabe/français |
| 8.5 | Chaque page web a-t-elle un titre de page ? | ✅ C | ✅ C | axe document-title |
| 8.10 | Les changements du sens de lecture sont-ils signalés ? | ❌ NC | ✅ C | dir="rtl" pour une page en arabe |
| 11.1 | Chaque champ de formulaire a-t-il une étiquette ? | ❌ NC | ✅ C | axe label, select-name + nom accessible lu par l'agent |
| 11.13 | La finalité d'un champ peut-elle être déduite ? | ✅ C | ✅ C | axe autocomplete-valid |

## À évaluer par un auditeur humain

- [ ] **1.2** — Images de décoration correctement ignorées
- [ ] **1.3** — Alternatives textuelles pertinentes (textes proposés par l'IA à valider)
- [ ] **3.1** — Information non donnée uniquement par la couleur
- [ ] **8.7** — Changements de langue (passages français marqués automatiquement, à confirmer)
- [ ] **10.7** — Prise de focus visible
- [ ] **11.2** — Étiquettes pertinentes
- [ ] **11.10** — Contrôle de saisie et messages d'erreur
- [ ] **12.8** — Ordre de tabulation cohérent
- [ ] **13.x** — Consultation (délais, documents bureautiques…)
- [ ] Les autres critères du référentiel (86 environ)

## Contenus non accessibles

- Critère 3.2 non respecté (axe color-contrast).

## Établissement de cette déclaration

- Technologies : HTML, CSS, JavaScript.
- Environnement de test : Chromium (Playwright), parcours au clavier seul et arbre d'accessibilité (rôle + nom accessible, comme NVDA/JAWS).
- Outils : axe-core, A11y Agent (agent de tâche, correcteur, vérificateur indépendant).

## Retour d'information et contact

_À compléter par l'organisme : adresse, formulaire, téléphone._
