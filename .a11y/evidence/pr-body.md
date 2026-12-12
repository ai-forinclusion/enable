## ♿ A11y Agent — correctifs d'accessibilité vérifiés

**1 problème(s) corrigé(s) et vérifié(s)** sur 13 détecté(s) automatiquement · 12 laissé(s) à un humain · vérification en 29.4 s (2 build(s) + re-scan).

> Ces chiffres ne mesurent que ce que les outils automatiques savent tester. Conformité : **non déterminée, audit complet requis.**

### Avant / après (mesuré)

| Page | Erreurs axe | dont critiques | Langue / sens | Cliquables hors clavier | Arrêts Tab |
|---|---|---|---|---|---|
| `inscription` | 4 → **3** ✅ | 3 → **3** | 0 → **0** | 1 → **1** | 6 → **6** |
| `facture` | 3 → **3** | 3 → **3** | 2 → **2** | 0 → **0** | 7 → **7** |

### 🧑‍🦯 La vraie tâche, par persona (clavier seul)

| Page | Persona | Avant | Après |
|---|---|---|---|
| `inscription` | Aveugle (lecteur d'écran) | ❌ bloquée (5 touches) — « Numéro de CIN » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. | ❌ bloquée (5 touches) — « Numéro de CIN » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. |
| `inscription` | Clavier seul | ❌ bloquée (16 touches) — « Valider l'inscription » ne reçoit jamais le focus avec Tab. | ❌ bloquée (16 touches) — « Valider l'inscription » ne reçoit jamais le focus avec Tab. |
| `inscription` | Malvoyant (200 %, 320 px) | ❌ bloquée (16 touches) — « Valider l'inscription » ne reçoit jamais le focus avec Tab. | ❌ bloquée (16 touches) — « Valider l'inscription » ne reçoit jamais le focus avec Tab. |
| `facture` | Aveugle (lecteur d'écran) | ❌ bloquée (5 touches) — « المبلغ » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. | ❌ bloquée (5 touches) — « المبلغ » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. |
| `facture` | Clavier seul | ❌ bloquée (17 touches) — Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur. | ❌ bloquée (17 touches) — Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur. |
| `facture` | Malvoyant (200 %, 320 px) | ❌ bloquée (17 touches) — Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur. | ❌ bloquée (17 touches) — Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur. |

_Pilote des parcours : scripted (rejeu déterministe des étapes, sans LLM). La réussite est vérifiée par le code (texte de confirmation), jamais par le modèle._

### ✅ Correctifs gardés (1)

#### `demo-app/src/index.css` — color-contrast
- **Qui était bloqué :** Personne malvoyante : texte trop pâle pour être lu
- **WCAG :** 1.4.3 Contraste (minimum) · pages : inscription
- **Preuve :** avant, `color-contrast` sur `demo-app/src/pages/Inscription.tsx:37` ; après re-scan : `color-contrast-9ef57d37` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/index.css
+++ b/demo-app/src/index.css
@@ -12,7 +12,7 @@
 .form label, .lbl { font-weight: 600; margin-top: 10px; }
 input, select { padding: 10px 12px; font-size: 16px; border: 1.5px solid #9fb6c1; border-radius: 8px; font-family: inherit; }
 input[type=checkbox] { width: 20px; height: 20px; }
-.hint { margin: 2px 0 0; font-size: 13px; color: #b4bcc2; }
+.hint { margin: 2px 0 0; font-size: 13px; color: #4a6572; }
 .facture { width: 260px; margin-top: 16px; }
 .btn { align-self: flex-start; margin-top: 16px; display: inline-block; border: none; font: inherit; font-size: 17px; font-weight: 600; background: #0b4f6c; color: #fff; padding: 12px 26px; border-radius: 10px; cursor: pointer; }
 .link { align-self: flex-start; background: none; border: none; padding: 0; margin-top: 12px; color: #0b4f6c; text-decoration: underline; font: inherit; cursor: pointer; }
```

### 👤 À traiter par un humain (12)

- [ ] `button-name` · `demo-app/src/App.tsx:12` · WCAG 4.1.2 — LLM fixer failed: replay: no recorded answer (952e868fc23e6b3c9aa8bdef)
- [ ] `image-alt` · `demo-app/src/pages/Inscription.tsx:21` · WCAG 1.1.1 — pas de correctif proposé
- [ ] `label` · `demo-app/src/pages/Inscription.tsx:36` · WCAG 4.1.2 — LLM fixer failed: replay: no recorded answer (2291e063875e4518141f2295)
- [ ] `clickable-not-focusable` · `demo-app/src/pages/Inscription.tsx:50` · WCAG 2.1.1, 4.1.2 — LLM fixer failed: replay: no recorded answer (2291e063875e4518141f2295)
- [ ] `image-alt` · `demo-app/src/pages/Facture.tsx:26` · WCAG 1.1.1 — LLM fixer failed: replay: no recorded answer (0f408a581c66c8c6b070a57e)
- [ ] `label` · `demo-app/src/pages/Facture.tsx:33` · WCAG 4.1.2 — LLM fixer failed: replay: no recorded answer (0f408a581c66c8c6b070a57e)
- [ ] `lang-mismatch` · `demo-app/src/pages/Facture.tsx:22` · WCAG 3.1.1 — LLM fixer failed: replay: no recorded answer (0f408a581c66c8c6b070a57e)
- [ ] `dir-missing` · `demo-app/src/pages/Facture.tsx:22` · WCAG 1.3.2 — LLM fixer failed: replay: no recorded answer (0f408a581c66c8c6b070a57e)
- [ ] `keyboard-trap` · `demo-app/src/components/Modal.tsx:25` · WCAG 2.1.2 — LLM fixer failed: replay: no recorded answer (10c3d2ebfb46de49ec62a584)
- [ ] `clickable-not-focusable` · `demo-app/src/components/Modal.tsx:26` · WCAG 2.1.1, 2.1.2 — LLM fixer failed: replay: no recorded answer (10c3d2ebfb46de49ec62a584)
- [ ] `name-missing` · `demo-app/src/pages/Inscription.tsx:36` · WCAG 4.1.2, 1.3.1 — LLM fixer failed: replay: no recorded answer (2291e063875e4518141f2295)
- [ ] `name-missing` · `demo-app/src/pages/Facture.tsx:33` · WCAG 4.1.2, 1.3.1 — LLM fixer failed: replay: no recorded answer (0f408a581c66c8c6b070a57e)

📄 [Brouillon de déclaration d'accessibilité (RGAA + tableau ACR)](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-9/.a11y/evidence/statement.md) · 🔊 [aperçu vocal (à télécharger et ouvrir)](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-9/.a11y/evidence/voice-preview.html) · 🖼️ captures [avant](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-9/.a11y/evidence/facture.png) / [après](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-9/.a11y/evidence/after-facture.png)

### 🔍 Non vérifié automatiquement

- **Auditeur vision (qualité des alt, focus visible, ordre RTL)** — non exécuté (failed) : inscription: replay: no recorded answer (82dc0a4ec39ada5c78836fb5); facture: replay: no recorded answer (e91617e35f07e5a4eadcb075)
- **1.1.1** — Pertinence des textes alternatifs proposés (relecture humaine)
- **1.3.1** — Structure et relations au-delà des étiquettes de formulaire
- **2.4.3** — Ordre de focus cohérent au-delà des parcours testés
- **2.4.7** — Focus visible (jugé par l'auditor vision seulement si une clé API est configurée)
- **3.3.1 / 3.3.3** — Messages d'erreur compréhensibles et suggestions de correction
- **1.4.4** — Agrandissement du texte à 200 % sur toutes les pages (seul le parcours testé l'est, à 320 px)

<details><summary>Journal de l'agent</summary>

```
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": false, "steps": 5, "findings": ["name-missing"]}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 17, "findings": []}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 17, "findings": []}
perceiver    page               {"page": "inscription", "violations": 4, "lang_issues": 0, "unreachable": 1, "tab_stops": 6, "duration_s": 1.67}
perceiver    page               {"page": "facture", "violations": 3, "lang_issues": 2, "unreachable": 0, "tab_stops": 7, "duration_s": 3.2}
walker       persona_skipped    {"persona": "attention", "reason": "unknown to this agent version"}
walker       persona_skipped    {"persona": "attention", "reason": "unknown to this agent version"}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": false, "steps": 5, "findings": ["name-missing"]}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": false, "steps": 5, "findings": ["name-missing"]}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 20, "findings": []}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 20, "findings": []}
verifier     verified           {"kept": 0, "dropped": 9, "evaluations": 17, "seconds": 232.8}
orchestrator exit               {"state": "VERIFY", "next": "RETRY", "seconds": 232.8}
orchestrator enter              {"state": "RETRY"}
locator      located            {"finding": "name-missing-b56b3d61", "file": "demo-app/src/pages/Inscription.tsx", "line": 36, "how": "data-src (walker)"}
locator      located            {"finding": "clickable-not-focusable-158c82cf", "file": "demo-app/src/pages/Inscription.tsx", "line": 50, "how": "data-src (walker)"}
locator      located            {"finding": "name-missing-35695298", "file": "demo-app/src/pages/Facture.tsx", "line": 33, "how": "data-src (walker)"}
locator      located            {"finding": "keyboard-trap-83194c8e", "file": "demo-app/src/components/Modal.tsx", "line": 25, "how": "data-src (walker)"}
locator      located            {"finding": "clickable-not-focusable-cc2bd71c", "file": "demo-app/src/components/Modal.tsx", "line": 26, "how": "data-src (walker)"}
orchestrator pass2_findings     {"findings": ["name-missing-b56b3d61", "name-missing-35695298"]}
orchestrator retry              {"findings": ["button-name-ee76ce20", "color-contrast-9ef57d37", "label-ddedb95a", "clickable-not-focusable-158c82cf", "label-9d9b35bd", "lang-mismatch-1c0f1784
orchestrator exit               {"state": "RETRY", "next": "FIX", "seconds": 0.0}
orchestrator enter              {"state": "FIX"}
fixer        file_fixed         {"file": "demo-app/src/App.tsx", "backend": "rules+llm", "edits": 0, "rejected": 0, "skipped": 1}
fixer        file_fixed         {"file": "demo-app/src/index.css", "backend": "rules", "edits": 1, "rejected": 0, "skipped": 0}
fixer        file_fixed         {"file": "demo-app/src/pages/Inscription.tsx", "backend": "rules+llm", "edits": 0, "rejected": 0, "skipped": 3}
fixer        file_fixed         {"file": "demo-app/src/pages/Facture.tsx", "backend": "rules+llm", "edits": 0, "rejected": 0, "skipped": 5}
fixer        file_fixed         {"file": "demo-app/src/components/Modal.tsx", "backend": "rules+llm", "edits": 0, "rejected": 0, "skipped": 2}
orchestrator exit               {"state": "FIX", "next": "VERIFY", "seconds": 2.99}
orchestrator enter              {"state": "VERIFY"}
perceiver    page               {"page": "inscription", "violations": 3, "lang_issues": 0, "unreachable": 1, "tab_stops": 6, "duration_s": 1.7}
perceiver    page               {"page": "facture", "violations": 3, "lang_issues": 2, "unreachable": 0, "tab_stops": 7, "duration_s": 1.63}
walker       persona_skipped    {"persona": "attention", "reason": "unknown to this agent version"}
walker       persona_skipped    {"persona": "attention", "reason": "unknown to this agent version"}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": false, "steps": 5, "findings": ["name-missing"]}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": false, "steps": 5, "findings": ["name-missing"]}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": false, "steps": 17, "findings": ["keyboard-trap", "clickable-not-focusable"]}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": false, "steps": 17, "findings": ["keyboard-trap", "clickable-not-focusable"]}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
perceiver    page               {"page": "inscription", "violations": 3, "lang_issues": 0, "unreachable": 1, "tab_stops": 6, "duration_s": 1.65}
perceiver    page               {"page": "facture", "violations": 3, "lang_issues": 2, "unreachable": 0, "tab_stops": 7, "duration_s": 1.62}
walker       persona_skipped    {"persona": "attention", "reason": "unknown to this agent version"}
walker       persona_skipped    {"persona": "attention", "reason": "unknown to this agent version"}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": false, "steps": 5, "findings": ["name-missing"]}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": false, "steps": 5, "findings": ["name-missing"]}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": false, "steps": 16, "findings": ["clickable-not-focusable"]}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": false, "steps": 17, "findings": ["keyboard-trap", "clickable-not-focusable"]}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": false, "steps": 17, "findings": ["keyboard-trap", "clickable-not-focusable"]}
verifier     verified           {"kept": 1, "dropped": 0, "evaluations": 2, "seconds": 29.4}
orchestrator exit               {"state": "VERIFY", "next": "RETRY", "seconds": 262.23}
orchestrator enter              {"state": "RETRY"}
orchestrator exit               {"state": "RETRY", "next": "REPORT", "seconds": 0.0}
orchestrator enter              {"state": "REPORT"}
```
</details>

<sub>A11y Agent · Playwright + axe-core · garde-fous Babel · vérificateur séparé · 3 réponses IA rejouées depuis .a11y/llm-cache (enregistrées lors d'un run précédent). Rien n'est fusionné automatiquement. · Licence team · ai-forinclusion · valable jusqu'au 2027-12-12</sub>