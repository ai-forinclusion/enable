## ♿ A11y Agent — correctifs d'accessibilité vérifiés

**6 problème(s) corrigé(s) et vérifié(s)** sur 23 détecté(s) automatiquement · 17 laissé(s) à un humain · vérification en 16.9 s (2 build(s) + re-scan).

> Ces chiffres ne mesurent que ce que les outils automatiques savent tester. Conformité : **non déterminée, audit complet requis.**

### Avant / après (mesuré)

| Page | Erreurs axe | dont critiques | Langue / sens | Cliquables hors clavier | Arrêts Tab |
|---|---|---|---|---|---|
| `francais` | 20 → **13** ✅ | 7 → **5** ✅ | 0 → **0** | 0 → **0** | 40 → **40** |

### 🧑‍🦯 La vraie tâche, par persona (clavier seul)

| Page | Persona | Avant | Après |
|---|---|---|---|
| `francais` | Aveugle (lecteur d'écran) | ❌ bloquée (0 touches) — bloquée à l'étape « Nom et prénom » : champ sans nom pour le lecteur d'écran | ✅ réussie (39 touches) · confirmation annoncée |
| `francais` | Clavier seul | ✅ réussie (39 touches) | ✅ réussie (39 touches) |
| `francais` | Malvoyant (200 %, 320 px) | ✅ réussie (39 touches) | ✅ réussie (39 touches) |
| `francais` | Attention / dyslexie (animations réduites) | ✅ réussie (39 touches) · 4 gêne(s) : interligne serré | ✅ réussie (39 touches) · 4 gêne(s) : interligne serré |

_Pilote des parcours : scripted (rejeu déterministe des étapes, sans LLM). La réussite est vérifiée par le code (texte de confirmation), jamais par le modèle._

### 🎯 Priorités pour l'utilisateur

**1 bloquant(s)** · 17 gênant(s) · 4 mineur(s) — « bloquant » = un parcours de persona a échoué dessus (mesuré).

| # | Niveau | Problème | Où | Pourquoi ça compte |
|---|---|---|---|---|
| 1 | bloquant | `name-missing` | _non localisé_ | bloque : aveugle |
| 2 | gênant | `button-name` | `site/fr.html:20` | Buttons must have discernible text |
| 3 | gênant | `button-name` | _non localisé_ | Buttons must have discernible text |
| 4 | gênant | `button-name` | _non localisé_ | Buttons must have discernible text |
| 5 | gênant | `image-alt` | _non localisé_ | Images must have alternative text |
| 6 | gênant | `image-alt` | `site/fr.html:39` | Images must have alternative text |
| 7 | gênant | `label` | `site/fr.html:59` | Form elements must have labels |
| 8 | gênant | `label` | `site/fr.html:61` | Form elements must have labels |

_Niveaux mesurés par les parcours ; ordre par règles, sans IA._

### ✅ Correctifs gardés (6)

#### `site/fr.html` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : francais
- **Preuve :** avant, `label` sur `None` ; après re-scan : `label-95201968` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (e4c9963264e090c31f86f079)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/fr.html
+++ b/site/fr.html
@@ -55,7 +55,7 @@
         <div class="join">
           <h3>Formulaire d'inscription</h3>
           <form id="join" onsubmit="event.preventDefault(); document.getElementById('ok').hidden = false;">
-            <span class="field">Nom et prénom</span>
+            <label class="field" for="nom">Nom et prénom</label>
             <input type="text" id="nom" name="nom">
             <span class="field">Adresse e-mail</span>
             <input type="email" id="email" name="email">
```

#### `site/fr.html` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : francais
- **Preuve :** avant, `label` sur `None` ; après re-scan : `label-a102005e` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (23b681691bc78bb11a7c9cb2)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/fr.html
+++ b/site/fr.html
@@ -57,7 +57,7 @@
           <form id="join" onsubmit="event.preventDefault(); document.getElementById('ok').hidden = false;">
             <span class="field">Nom et prénom</span>
             <input type="text" id="nom" name="nom">
-            <span class="field">Adresse e-mail</span>
+            <label class="field" for="email">Adresse e-mail</label>
             <input type="email" id="email" name="email">
             <button type="submit">Valider mon inscription</button>
             <p id="ok" class="ok" hidden>Inscription enregistrée</p>
```

#### `site/style.css` — color-contrast
- **Qui était bloqué :** Personne malvoyante : texte trop pâle pour être lu
- **WCAG :** 1.4.3 Contraste (minimum) · pages : francais
- **Preuve :** avant, `color-contrast` sur `site/fr.html:12` ; après re-scan : `color-contrast-b440ec99` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (fb68e25252832c10c162b2b9)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/style.css
+++ b/site/style.css
@@ -10,7 +10,7 @@
 .topbar .wrap { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; min-height: 36px; }
 .topbar a { display: inline-block; color: #fff; margin: 0 10px; }
 .muted { color: #a9b4ba; }
-.topbar .muted { color: #7fa7b8; }
+.topbar .muted { color: #ffffff; }
 .head { display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between; align-items: center; padding: 8px; }
 .logo { display: flex; align-items: center; gap: 12px; }
 .logo .mark { width: 52px; height: 52px; border-radius: 50%; background: #f2b134; display: grid; place-items: center; font-weight: 700; color: #0b4f6c; font-size: 22px; }
```

#### `site/style.css` — color-contrast
- **Qui était bloqué :** Personne malvoyante : texte trop pâle pour être lu
- **WCAG :** 1.4.3 Contraste (minimum) · pages : francais
- **Preuve :** avant, `color-contrast` sur `site/fr.html:21` ; après re-scan : `color-contrast-4feb4b53` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (95de08501dbec0f06830a11a)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/style.css
+++ b/site/style.css
@@ -15,7 +15,7 @@
 .logo { display: flex; align-items: center; gap: 12px; }
 .logo .mark { width: 52px; height: 52px; border-radius: 50%; background: #f2b134; display: grid; place-items: center; font-weight: 700; color: #0b4f6c; font-size: 22px; }
 .logo .name { margin: 0; font-size: 22px; font-weight: 700; color: #0b4f6c; line-height: 1.2; }
-.archive { background: #8fc1ab; color: #e8f3ee; padding: 6px 12px; border-radius: 4px; font-weight: 700; }
+.archive { background: #8fc1ab; color: #1d2b33; padding: 6px 12px; border-radius: 4px; font-weight: 700; }
 .tools { background: #eef3f6; border-radius: 6px; display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; flex-wrap: wrap; gap: 6px; }
 .tools .links a { margin-inline-start: 12px; color: #1d2b33; display: inline-flex; gap: 6px; align-items: center; }
 .size button { background: #fff; color: #c3ccd1; border: 1px solid #e6ecef; padding: 2px 8px; font: inherit; cursor: pointer; }
```

#### `site/style.css` — color-contrast
- **Qui était bloqué :** Personne malvoyante : texte trop pâle pour être lu
- **WCAG :** 1.4.3 Contraste (minimum) · pages : francais
- **Preuve :** avant, `color-contrast` sur `site/fr.html:40` ; après re-scan : `color-contrast-ed883e1e` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (f3e152bba1212c988f3593e7)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/style.css
+++ b/site/style.css
@@ -9,7 +9,7 @@
 .topbar { background: #0b4f6c; color: #fff; font-size: 14px; }
 .topbar .wrap { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; min-height: 36px; }
 .topbar a { display: inline-block; color: #fff; margin: 0 10px; }
-.muted { color: #a9b4ba; }
+.muted { color: #4a6572; }
 .topbar .muted { color: #7fa7b8; }
 .head { display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between; align-items: center; padding: 8px; }
 .logo { display: flex; align-items: center; gap: 12px; }
```

#### `site/fr.html` — status-not-announced
- **Qui était bloqué :** La confirmation s'affiche mais le lecteur d'écran ne l'annonce pas.
- **WCAG :** 4.1.3 · pages : francais
- **Preuve :** avant, `status-not-announced` sur `html:<p id="ok" class="ok">Inscription enregistrée` ; après re-scan : `status-not-announced-f72b703e` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (4c582b015a184ffd84cefd39)), correctif par règle gardé sur les seules mesures · correcteur `rules`
- **Découvert en 2e passe :** cette étape n'était atteignable qu'après les premiers correctifs.

```diff
--- a/site/fr.html
+++ b/site/fr.html
@@ -60,7 +60,7 @@
             <span class="field">Adresse e-mail</span>
             <input type="email" id="email" name="email">
             <button type="submit">Valider mon inscription</button>
-            <p id="ok" class="ok" hidden>Inscription enregistrée</p>
+            <p role="status" id="ok" class="ok" hidden>Inscription enregistrée</p>
           </form>
         </div>
       </div>
```

### 👤 À traiter par un humain (17)

- [ ] `button-name` · `site/fr.html:20` · WCAG 4.1.2 — LLM fixer failed: replay: no recorded answer (ff989d6cdaecd2968054789b)
- [ ] `button-name` · `<button type="button" class="icon">` (page francais) · WCAG 4.1.2 — 4 matches by class: ambiguous
- [ ] `button-name` · `<button type="button" class="icon"><svg viewBox="0 0 24 24" width="16"…` (page francais) · WCAG 4.1.2 — 4 matches by class: ambiguous
- [ ] `color-contrast` · `<button type="button">A-</button>` (page francais) · WCAG 1.4.3 — 10 matches by attribute type: ambiguous
- [ ] `color-contrast` · `<button type="button">A+</button>` (page francais) · WCAG 1.4.3 — 10 matches by attribute type: ambiguous
- [ ] `color-contrast` · `site/style.css:40` · WCAG 1.4.3 — pas de correctif proposé
- [ ] `color-contrast` · `<button type="submit">Valider mon inscription</button>` (page francais) · WCAG 1.4.3 — no CSS rule sets this color
- [ ] `color-contrast` · `site/style.css:37` · WCAG 1.4.3 — no brand color meets the ratio
- [ ] `color-contrast` · `<small>Service des affaires étudiantes</small>` (page francais) · WCAG 1.4.3 — no CSS rule sets this color
- [ ] `image-alt` · `<img src="icon.svg">` (page francais) · WCAG 1.1.1 — 14 matches by attribute src: ambiguous
- [ ] `image-alt` · `site/fr.html:39` · WCAG 1.1.1 — LLM fixer failed: replay: no recorded answer (ff989d6cdaecd2968054789b)
- [ ] `link-name` · `site/fr.html:30` · WCAG 2.4.4, 4.1.2 — LLM fixer failed: replay: no recorded answer (ff989d6cdaecd2968054789b)
- [ ] `line-height-tight` · `site/fr.html:45` · WCAG 1.4.8 — LLM fixer failed: replay: no recorded answer (ff989d6cdaecd2968054789b)
- [ ] `line-height-tight` · `site/fr.html:47` · WCAG 1.4.8 — LLM fixer failed: replay: no recorded answer (ff989d6cdaecd2968054789b)
- [ ] `line-height-tight` · `site/fr.html:48` · WCAG 1.4.8 — LLM fixer failed: replay: no recorded answer (ff989d6cdaecd2968054789b)
- [ ] `line-height-tight` · page francais · WCAG 1.4.8 — page-level: no single line to change
- [ ] `name-missing` · page francais · WCAG 4.1.2, 1.3.1 — no data-src for this element

📄 Brouillon de déclaration d'accessibilité (RGAA + tableau ACR) : `reports/statement.md` · 🔊 aperçu vocal (à télécharger et ouvrir) : `reports/voice-preview.html` · 🖼️ captures `francais` avant : `reports/francais.png` / après : `reports/after-francais.png`

### 🎙️ Amira raconte (persona aveugle, à la première personne)

**`francais`** — Avant, j'ai été bloquée sur « francais » : « Nom et prénom » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. Après le correctif, j'ai terminé seule en 39 touches et on m'a annoncé la confirmation.

> قبل، تبلوكيت في « francais »، القارئ متاعي ما قاللي شنوّة نعمّر. بعد التصليح، كمّلت وحدي في 39 ضغطات وسمعت التأكيد.

_Récit construit uniquement sur les faits mesurés par le parcours (réussite, touches, annonces). Modèle de texte fixe, sans IA._

### 💡 Suggestions de simplification (persona attention / dyslexie)

> Conseil seulement : l'agent **ne modifie pas** vos textes. Le choix des mots vous appartient, et une phrase raccourcie peut perdre un sens juridique. Relisez chaque proposition.

**Je pense qu'on peut alléger la page `francais`** : 36 éléments interactifs dans le contenu principal : regroupez les actions secondaires (menu « Plus », étapes) pour garder une seule action principale visible. Ne supprimez aucune fonction.

### 🔍 Non vérifié automatiquement

- **Auditeur vision (qualité des alt, focus visible, ordre RTL)** — non exécuté (failed) : francais: replay: no recorded answer (c7bd596f3eec7e5e65555be7)
- **1.1.1** — Pertinence des textes alternatifs proposés (relecture humaine)
- **1.3.1** — Structure et relations au-delà des étiquettes de formulaire
- **2.4.3** — Ordre de focus cohérent au-delà des parcours testés
- **2.4.7** — Focus visible (jugé par l'auditor vision seulement si une clé API est configurée)
- **3.3.1 / 3.3.3** — Messages d'erreur compréhensibles et suggestions de correction
- **1.4.4** — Agrandissement du texte à 200 % sur toutes les pages (seul le parcours testé l'est, à 320 px)

<details><summary>Journal de l'agent</summary>

```
locator      located            {"finding": "color-contrast-ed883e1e", "file": "site/style.css", "line": 12, "how": "css rule for element class"}
locator      located            {"finding": "color-contrast-c41b24aa", "file": "site/style.css", "line": 40, "how": "css rule for element class"}
locator      needs_human        {"finding": "color-contrast-b8a997a1", "file": null, "line": null, "how": "no CSS rule sets this color"}
locator      located            {"finding": "color-contrast-efcfab1d", "file": "site/style.css", "line": 37, "how": "css rule for element class"}
locator      needs_human        {"finding": "color-contrast-c57d1261", "file": null, "line": null, "how": "no CSS rule sets this color"}
locator      needs_human        {"finding": "image-alt-be39da25", "file": null, "line": null, "how": "14 matches by attribute src: ambiguous"}
locator      located            {"finding": "image-alt-ab587d39", "file": "site/fr.html", "line": 39, "how": "found by class in this page's file"}
locator      located            {"finding": "label-95201968", "file": "site/fr.html", "line": 59, "how": "found by id in this page's file"}
locator      located            {"finding": "label-a102005e", "file": "site/fr.html", "line": 61, "how": "found by id in this page's file"}
locator      located            {"finding": "link-name-3aaf5049", "file": "site/fr.html", "line": 30, "how": "found by attribute href in this page's file"}
locator      located            {"finding": "line-height-tight-3b2cfe49", "file": "site/fr.html", "line": 45, "how": "source search"}
locator      located            {"finding": "line-height-tight-2cc343d3", "file": "site/fr.html", "line": 47, "how": "source search"}
locator      located            {"finding": "line-height-tight-8546bf45", "file": "site/fr.html", "line": 48, "how": "source search"}
locator      needs_human        {"finding": "line-height-tight-a6e7ca05", "file": null, "line": null, "how": "source search"}
locator      needs_human        {"finding": "name-missing-5b4815fd", "file": null, "line": null, "how": "source search (walker)"}
triage       triage_llm_failed  {"error": "replay: no recorded answer (2158c2a7cfe33b2ca92e66fd)"}
graph        exit               {"state": "LOCATE", "next": "FIX", "seconds": 0.02}
graph        enter              {"state": "FIX"}
fixer        file_fixed         {"file": "site/fr.html", "backend": "rules+llm", "edits": 2, "rejected": 0, "skipped": 6}
fixer        file_fixed         {"file": "site/style.css", "backend": "rules", "edits": 3, "rejected": 1, "skipped": 1}
graph        exit               {"state": "FIX", "next": "VERIFY", "seconds": 0.01}
graph        enter              {"state": "VERIFY"}
perceiver    page               {"page": "francais", "violations": 4, "lang_issues": 0, "unreachable": 0, "tab_stops": 40, "reading": 4, "duration_s": 2.66}
walker       walk               {"page": "francais", "persona": "attention", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "blind", "driver": "scripted", "success": true, "steps": 39, "findings": ["status-not-announced"]}
walker       walk               {"page": "francais", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 39, "findings": []}
perceiver    page               {"page": "francais", "violations": 4, "lang_issues": 0, "unreachable": 0, "tab_stops": 40, "reading": 4, "duration_s": 2.7}
walker       walk               {"page": "francais", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "attention", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "blind", "driver": "scripted", "success": true, "steps": 39, "findings": ["status-not-announced"]}
verifier     verified           {"kept": 5, "dropped": 0, "evaluations": 2, "seconds": 16.5}
graph        exit               {"state": "VERIFY", "next": "RETRY", "seconds": 16.52}
graph        enter              {"state": "RETRY"}
locator      located            {"finding": "status-not-announced-f72b703e", "file": "site/fr.html", "line": 63, "how": "source search (walker)"}
orchestrator pass2_findings     {"findings": ["status-not-announced-f72b703e"]}
orchestrator retry              {"findings": ["status-not-announced-f72b703e"]}
graph        exit               {"state": "RETRY", "next": "FIX", "seconds": 0.0}
graph        enter              {"state": "FIX"}
fixer        file_fixed         {"file": "site/fr.html", "backend": "rules", "edits": 1, "rejected": 0, "skipped": 0}
graph        exit               {"state": "FIX", "next": "VERIFY", "seconds": 0.02}
graph        enter              {"state": "VERIFY"}
perceiver    page               {"page": "francais", "violations": 4, "lang_issues": 0, "unreachable": 0, "tab_stops": 40, "reading": 4, "duration_s": 2.72}
walker       walk               {"page": "francais", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "attention", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "blind", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 39, "findings": []}
perceiver    page               {"page": "francais", "violations": 4, "lang_issues": 0, "unreachable": 0, "tab_stops": 40, "reading": 4, "duration_s": 2.71}
walker       walk               {"page": "francais", "persona": "attention", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "francais", "persona": "blind", "driver": "scripted", "success": true, "steps": 39, "findings": []}
verifier     verified           {"kept": 6, "dropped": 0, "evaluations": 2, "seconds": 16.9}
graph        exit               {"state": "VERIFY", "next": "RETRY", "seconds": 33.43}
graph        enter              {"state": "RETRY"}
graph        exit               {"state": "RETRY", "next": "REPORT", "seconds": 0.0}
graph        enter              {"state": "REPORT"}
narrator     narration_llm_failed {"page": "francais", "error": "replay: no recorded answer (0ac0283ce464b9ff31a04820)"}
orchestrator amira              {"pages": ["francais"], "sources": ["template"]}
```
</details>

<sub>A11y Agent · Playwright + axe-core · garde-fous Babel · vérificateur séparé · sans LLM (règles déterministes). Rien n'est fusionné automatiquement. · Licence team · universite-horizon · valable jusqu'au 2026-12-16</sub>