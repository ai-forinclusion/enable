# Déclaration d'accessibilité — BROUILLON généré automatiquement

> ⚠️ Projet produit par A11y Agent le 2026-12-12. Sans valeur officielle tant qu'un auditeur humain n'a pas évalué l'ensemble des critères et validé les textes proposés par l'IA.

## État de conformité

**Non déterminé — audit complet requis.** Les tests automatiques ne couvrent qu'une partie des critères (RGAA 4.1 / WCAG 2.1 niveau AA). Pages testées : inscription, facture.

## Résultats des tests automatiques (après correctifs vérifiés)

- Critères WCAG 2.1 A/AA exercés par un test automatique : **15 sur 50**.
- Critères avec un défaut encore détecté : **7**.
- Critères non évalués : **35** (à évaluer par un auditeur).
- Correctifs vérifiés dans cette PR : 1.

## Contenus non accessibles (défauts encore détectés)

- **4.1.2** — `demo-app/src/App.tsx:12` : Buttons must have discernible text
- **1.1.1** — `demo-app/src/pages/Inscription.tsx:21` : Images must have alternative text
- **4.1.2** — `demo-app/src/pages/Inscription.tsx:36` : Form elements must have labels
- **2.1.1, 4.1.2** — `demo-app/src/pages/Inscription.tsx:50` : « Valider l'inscription » looks clickable but the keyboard can never reach it.
- **1.1.1** — `demo-app/src/pages/Facture.tsx:26` : Images must have alternative text
- **4.1.2** — `demo-app/src/pages/Facture.tsx:33` : Form elements must have labels
- **3.1.1** — `demo-app/src/pages/Facture.tsx:22` : Content declared lang="fr" but it is Arabic: screen readers read it with the wrong voice.
- **1.3.2** — `demo-app/src/pages/Facture.tsx:22` : Arabic content without dir="rtl": right-to-left only comes from CSS, not from the document semantics.
- **2.1.2** — `demo-app/src/components/Modal.tsx:25` : Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur.
- **2.1.1, 2.1.2** — `demo-app/src/components/Modal.tsx:26` : La seule sortie « × » est un élément cliquable que le clavier n'atteint pas.
- **4.1.2, 1.3.1** — `demo-app/src/pages/Inscription.tsx:36` : « Numéro de CIN » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom.
- **4.1.2, 1.3.1** — `demo-app/src/pages/Facture.tsx:33` : « المبلغ » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom.

## Tableau de conformité (format ACR / VPAT — WCAG 2.1 A et AA)

| Critère | Niveau | Intitulé | Résultat | Mesuré par |
|---|---|---|---|---|
| 1.1.1 | A | Contenu non textuel | ❌ Défaut détecté | axe-core (alt présent) |
| 1.2.1 | A | Contenu seulement audio ou vidéo (pré-enregistré) | — Non évalué | — |
| 1.2.2 | A | Sous-titres (pré-enregistrés) | — Non évalué | — |
| 1.2.3 | A | Audio-description ou version de remplacement | — Non évalué | — |
| 1.2.4 | AA | Sous-titres (en direct) | — Non évalué | — |
| 1.2.5 | AA | Audio-description (pré-enregistrée) | — Non évalué | — |
| 1.3.1 | A | Information et relations | ❌ Défaut détecté | axe-core |
| 1.3.2 | A | Ordre séquentiel logique | ❌ Défaut détecté | contrôle dir/RTL |
| 1.3.3 | A | Caractéristiques sensorielles | — Non évalué | — |
| 1.3.4 | AA | Orientation | — Non évalué | — |
| 1.3.5 | AA | Identifier la finalité de la saisie | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | axe-core (autocomplete) |
| 1.4.1 | A | Utilisation de la couleur | — Non évalué | — |
| 1.4.2 | A | Contrôle du son | — Non évalué | — |
| 1.4.3 | AA | Contraste (minimum) | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | axe-core (contraste calculé) |
| 1.4.4 | AA | Redimensionnement du texte | — Non évalué | — |
| 1.4.5 | AA | Texte sous forme d'image | — Non évalué | — |
| 1.4.10 | AA | Redistribution | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | parcours malvoyant à 320 px |
| 1.4.11 | AA | Contraste du contenu non textuel | — Non évalué | — |
| 1.4.12 | AA | Espacement du texte | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | axe-core |
| 1.4.13 | AA | Contenu au survol ou au focus | — Non évalué | — |
| 2.1.1 | A | Clavier | ❌ Défaut détecté | parcours clavier des 3 personas |
| 2.1.2 | A | Pas de piège au clavier | ❌ Défaut détecté | sonde de piège clavier |
| 2.1.4 | A | Raccourcis clavier utilisant des caractères | — Non évalué | — |
| 2.2.1 | A | Réglage du délai | — Non évalué | — |
| 2.2.2 | A | Mettre en pause, arrêter, masquer | — Non évalué | — |
| 2.3.1 | A | Pas plus de trois flashs | — Non évalué | — |
| 2.4.1 | A | Contourner des blocs | — Non évalué | — |
| 2.4.2 | A | Titre de page | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | axe-core |
| 2.4.3 | A | Parcours du focus | — Non évalué | — |
| 2.4.4 | A | Fonction du lien (selon le contexte) | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | axe-core |
| 2.4.5 | AA | Accès multiples | — Non évalué | — |
| 2.4.6 | AA | En-têtes et étiquettes | — Non évalué | — |
| 2.4.7 | AA | Visibilité du focus | — Non évalué | — |
| 2.5.1 | A | Gestes pour le contrôle du pointeur | — Non évalué | — |
| 2.5.2 | A | Annulation de l'action du pointeur | — Non évalué | — |
| 2.5.3 | A | Étiquette dans le nom | — Non évalué | — |
| 2.5.4 | A | Activation par le mouvement | — Non évalué | — |
| 3.1.1 | A | Langue de la page | ❌ Défaut détecté | axe-core + contrôle langue du contenu |
| 3.1.2 | AA | Langue d'un passage | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | contrôle langue du contenu |
| 3.2.1 | A | Au focus | — Non évalué | — |
| 3.2.2 | A | À la saisie | — Non évalué | — |
| 3.2.3 | AA | Navigation cohérente | — Non évalué | — |
| 3.2.4 | AA | Identification cohérente | — Non évalué | — |
| 3.3.1 | A | Identification des erreurs | — Non évalué | — |
| 3.3.2 | A | Étiquettes ou instructions | — Non évalué | — |
| 3.3.3 | AA | Suggestion après une erreur | — Non évalué | — |
| 3.3.4 | AA | Prévention des erreurs (juridiques, financières, de données) | — Non évalué | — |
| 4.1.1 | A | Analyse syntaxique | — Non évalué | — |
| 4.1.2 | A | Nom, rôle et valeur | ❌ Défaut détecté | axe-core + parcours lecteur d'écran |
| 4.1.3 | AA | Messages d'état | ⚪ Aucun défaut détecté par les tests automatiques (n'atteste pas la conformité) | parcours lecteur d'écran (message annoncé ?) |

## Établissement de cette déclaration

- Technologies : HTML, CSS, JavaScript (React).
- Environnement de test : Chromium (Playwright) ; arbre d'accessibilité comme NVDA/JAWS ; parcours au clavier seul ; persona malvoyante à 320 px, échelle 2.
- Outils : axe-core, A11y Agent (perceiver, walker, verifier), modèle 3 réponses IA rejouées depuis .a11y/llm-cache (enregistrées lors d'un run précédent).

## Retour d'information et contact

_À compléter par l'organisme (adresse, formulaire, délai de réponse)._

## Voies de recours

_À compléter selon la juridiction (ex. France : Défenseur des droits)._
