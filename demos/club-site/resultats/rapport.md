## ♿ A11y Agent — correctifs d'accessibilité vérifiés

**11 problème(s) corrigé(s) et vérifié(s)** sur 23 détecté(s) automatiquement · 12 laissé(s) à un humain · vérification en 24.5 s (2 build(s) + re-scan).

> Ces chiffres ne mesurent que ce que les outils automatiques savent tester. Conformité : **non déterminée, audit complet requis.**

### Avant / après (mesuré)

| Page | Erreurs axe | dont critiques | Langue / sens | Cliquables hors clavier | Arrêts Tab |
|---|---|---|---|---|---|
| `accueil` | 7 → **4** ✅ | 5 → **3** ✅ | 2 → **0** ✅ | 0 → **0** | 40 → **40** |
| `francais` | 8 → **3** ✅ | 4 → **2** ✅ | 0 → **0** | 0 → **0** | 21 → **21** |

### 🧑‍🦯 La vraie tâche, par persona (clavier seul)

| Page | Persona | Avant | Après |
|---|---|---|---|
| `accueil` | Aveugle (lecteur d'écran) | ✅ réussie (0 touches) · confirmation NON annoncée | ✅ réussie (39 touches) · confirmation annoncée |
| `accueil` | Clavier seul | ✅ réussie (39 touches) | ✅ réussie (39 touches) |
| `accueil` | Malvoyant (200 %, 320 px) | ✅ réussie (39 touches) | ✅ réussie (39 touches) |
| `accueil` | Attention / dyslexie (animations réduites) | ✅ réussie (39 touches) · 4 gêne(s) : interligne serré | ✅ réussie (39 touches) · 4 gêne(s) : interligne serré |
| `francais` | Aveugle (lecteur d'écran) | ✅ réussie (0 touches) · confirmation NON annoncée | ✅ réussie (23 touches) · confirmation annoncée |
| `francais` | Clavier seul | ✅ réussie (23 touches) | ✅ réussie (23 touches) |
| `francais` | Malvoyant (200 %, 320 px) | ✅ réussie (23 touches) | ✅ réussie (23 touches) |
| `francais` | Attention / dyslexie (animations réduites) | ✅ réussie (23 touches) · aucune gêne mesurée | ✅ réussie (23 touches) · aucune gêne mesurée |

_Pilote des parcours : scripted (rejeu déterministe des étapes, sans LLM). La réussite est vérifiée par le code (texte de confirmation), jamais par le modèle._

### 🎯 Priorités pour l'utilisateur

**0 bloquant(s)** · 18 gênant(s) · 5 mineur(s) — « bloquant » = un parcours de persona a échoué dessus (mesuré).

| # | Niveau | Problème | Où | Pourquoi ça compte |
|---|---|---|---|---|
| 1 | gênant | `button-name` | `site/index.html:20` | Buttons must have discernible text |
| 2 | gênant | `image-alt` | _non localisé_ | Images must have alternative text |
| 3 | gênant | `image-alt` | `site/index.html:39` | Images must have alternative text |
| 4 | gênant | `label` | `site/index.html:59` | Form elements must have labels |
| 5 | gênant | `label` | `site/index.html:61` | Form elements must have labels |
| 6 | gênant | `image-alt` | `site/fr.html:29` | Images must have alternative text |
| 7 | gênant | `label` | `site/fr.html:43` | Form elements must have labels |
| 8 | gênant | `label` | `site/fr.html:45` | Form elements must have labels |

_Niveaux mesurés par les parcours ; ordre par règles, sans IA._

### ✅ Correctifs gardés (9)

#### `site/index.html` — dir-missing, html-has-lang, lang-mismatch
- **Qui était bloqué :** <html> element must have a lang attribute
- **WCAG :** 1.3.2 Ordre séquentiel logique, 3.1.1 Langue de la page · pages : accueil
- **Preuve :** avant, `html-has-lang` sur `None` ; après re-scan : `html-has-lang-0a5cbe7a` absent ✅, `lang-mismatch-45335d84` absent ✅, `dir-missing-39690660` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (443e3dabfb50de3526f680ed)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/index.html
+++ b/site/index.html
@@ -1,5 +1,5 @@
 <!DOCTYPE html>
-<html>
+<html lang="ar" dir="rtl">
 <head>
 <meta charset="utf-8">
 <meta name="viewport" content="width=device-width, initial-scale=1">
```

#### `site/index.html` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : accueil
- **Preuve :** avant, `label` sur `None` ; après re-scan : `label-14d7afb4` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (c8bf25cc795e711dcbb859c1)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/index.html
+++ b/site/index.html
@@ -55,7 +55,7 @@
         <div class="join">
           <h3>الانضمام إلى النادي</h3>
           <form id="join" onsubmit="event.preventDefault(); document.getElementById('ok').hidden = false;">
-            <span class="field">الاسم واللقب</span>
+            <label class="field" for="nom">الاسم واللقب</label>
             <input type="text" id="nom" name="nom">
             <span class="field">البريد الإلكتروني</span>
             <input type="email" id="email" name="email">
```

#### `site/index.html` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : accueil
- **Preuve :** avant, `label` sur `None` ; après re-scan : `label-61bbad6d` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (af71a94ac042d9305776055c)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/index.html
+++ b/site/index.html
@@ -57,7 +57,7 @@
           <form id="join" onsubmit="event.preventDefault(); document.getElementById('ok').hidden = false;">
             <span class="field">الاسم واللقب</span>
             <input type="text" id="nom" name="nom">
-            <span class="field">البريد الإلكتروني</span>
+            <label class="field" for="email">البريد الإلكتروني</label>
             <input type="email" id="email" name="email">
             <button type="submit">التسجيل في النادي</button>
             <p id="ok" class="ok" hidden>تم التسجيل</p>
```

#### `site/index.html` — status-not-announced
- **Qui était bloqué :** La confirmation s'affiche mais le lecteur d'écran ne l'annonce pas.
- **WCAG :** 4.1.3 · pages : accueil
- **Preuve :** avant, `status-not-announced` sur `html:<p id="ok" class="ok" hidden="">تم التسجيل` ; après re-scan : `status-not-announced-8a3d258b` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (9cb704145fd7ab2342805afe)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/index.html
+++ b/site/index.html
@@ -60,7 +60,7 @@
             <span class="field">البريد الإلكتروني</span>
             <input type="email" id="email" name="email">
             <button type="submit">التسجيل في النادي</button>
-            <p id="ok" class="ok" hidden>تم التسجيل</p>
+            <p role="status" id="ok" class="ok" hidden>تم التسجيل</p>
           </form>
         </div>
       </div>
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
- **Preuve :** avant, `color-contrast` sur `site/fr.html:35` ; après re-scan : `color-contrast-ed883e1e` absent ✅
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

#### `site/fr.html` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : francais
- **Preuve :** avant, `label` sur `None` ; après re-scan : `label-206e62e2` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (89c9633c0b8bab5341db4eb0)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/fr.html
+++ b/site/fr.html
@@ -39,7 +39,7 @@
       <h2>Rejoindre le club</h2>
       <div class="body">
         <form id="join" onsubmit="event.preventDefault(); document.getElementById('ok').hidden = false;">
-          <span class="field">Nom et prénom</span>
+          <label class="field" for="nom">Nom et prénom</label>
           <input type="text" id="nom" name="nom">
           <span class="field">Adresse e-mail</span>
           <input type="email" id="email" name="email">
```

#### `site/fr.html` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : francais
- **Preuve :** avant, `label` sur `None` ; après re-scan : `label-d54b9164` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (22dec5f3c1c6c0362849e89d)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/fr.html
+++ b/site/fr.html
@@ -41,7 +41,7 @@
         <form id="join" onsubmit="event.preventDefault(); document.getElementById('ok').hidden = false;">
           <span class="field">Nom et prénom</span>
           <input type="text" id="nom" name="nom">
-          <span class="field">Adresse e-mail</span>
+          <label class="field" for="email">Adresse e-mail</label>
           <input type="email" id="email" name="email">
           <button type="submit">S'inscrire au club</button>
           <p id="ok" class="ok" hidden>Inscription enregistrée</p>
```

#### `site/fr.html` — status-not-announced
- **Qui était bloqué :** La confirmation s'affiche mais le lecteur d'écran ne l'annonce pas.
- **WCAG :** 4.1.3 · pages : francais
- **Preuve :** avant, `status-not-announced` sur `html:<p id="ok" class="ok" hidden="">Inscription enregistrée` ; après re-scan : `status-not-announced-a1201c18` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (1564ee50326aa5e4c436c078)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/site/fr.html
+++ b/site/fr.html
@@ -44,7 +44,7 @@
           <span class="field">Adresse e-mail</span>
           <input type="email" id="email" name="email">
           <button type="submit">S'inscrire au club</button>
-          <p id="ok" class="ok" hidden>Inscription enregistrée</p>
+          <p role="status" id="ok" class="ok" hidden>Inscription enregistrée</p>
         </form>
       </div>
     </section>
```

### ♻️ Résolus par un autre correctif

- `button-name` · `site/index.html:20` (WCAG 4.1.2) — Buttons must have discernible text → absent au re-parcours.
- `image-alt` · `site/index.html:39` (WCAG 1.1.1) — Images must have alternative text → absent au re-parcours.
- `link-name` · `site/index.html:30` (WCAG 2.4.4, 4.1.2) — Links must have discernible text → absent au re-parcours.
- `image-alt` · `site/fr.html:29` (WCAG 1.1.1) — Images must have alternative text → absent au re-parcours.
- `link-name` · `site/fr.html:24` (WCAG 2.4.4, 4.1.2) — Links must have discernible text → absent au re-parcours.
- `line-height-tight` · `site/index.html:45` (WCAG 1.4.8) — Interligne de 1.25 : les lignes se mélangent (recommandé : 1,5). → absent au re-parcours.
- `line-height-tight` · `site/index.html:46` (WCAG 1.4.8) — Interligne de 1.25 : les lignes se mélangent (recommandé : 1,5). → absent au re-parcours.
- `line-height-tight` · `site/index.html:48` (WCAG 1.4.8) — Interligne de 1.25 : les lignes se mélangent (recommandé : 1,5). → absent au re-parcours.

### 👤 À traiter par un humain (4)

- [ ] `image-alt` · `None:None` · WCAG 1.1.1 — 10 matches by attribute src: ambiguous
- [ ] `line-height-tight` · `None:None` · WCAG 1.4.8 — page-level: no single line to change
- [ ] `name-missing` · `None:None` · WCAG 4.1.2, 1.3.1 — no data-src for this element
- [ ] `name-missing` · `None:None` · WCAG 4.1.2, 1.3.1 — no data-src for this element

📄 Brouillon de déclaration d'accessibilité (RGAA + tableau ACR) : `reports/statement.md` · 🔊 aperçu vocal (à télécharger et ouvrir) : `reports/voice-preview.html` · 🖼️ captures `accueil` avant : `reports/accueil.png` / après : `reports/after-accueil.png`

### 🎙️ Amira raconte (persona aveugle, à la première personne)

**`accueil`** — Avant, j'arrivais au bout de « accueil » en 0 touches. Après le correctif, j'ai terminé seule en 39 touches et on m'a annoncé la confirmation.

> قبل، كمّلت « accueil » في 0 ضغطات. بعد التصليح، كمّلت وحدي في 39 ضغطات وسمعت التأكيد.

**`francais`** — Avant, j'arrivais au bout de « francais » en 0 touches. Après le correctif, j'ai terminé seule en 23 touches et on m'a annoncé la confirmation.

> قبل، كمّلت « francais » في 0 ضغطات. بعد التصليح، كمّلت وحدي في 23 ضغطات وسمعت التأكيد.

_Récit construit uniquement sur les faits mesurés par le parcours (réussite, touches, annonces). Modèle de texte fixe, sans IA._

### 💡 Suggestions de simplification (persona attention / dyslexie)

> Conseil seulement : l'agent **ne modifie pas** vos textes. Le choix des mots vous appartient, et une phrase raccourcie peut perdre un sens juridique. Relisez chaque proposition.

**Je pense qu'on peut alléger la page `accueil`** : 36 éléments interactifs dans le contenu principal : regroupez les actions secondaires (menu « Plus », étapes) pour garder une seule action principale visible. Ne supprimez aucune fonction.

**Je pense qu'on peut alléger la page `francais`** : 16 éléments interactifs dans le contenu principal : regroupez les actions secondaires (menu « Plus », étapes) pour garder une seule action principale visible. Ne supprimez aucune fonction.

### 🔍 Non vérifié automatiquement

- **Auditeur vision (qualité des alt, focus visible, ordre RTL)** — non exécuté (failed) : accueil: replay: no recorded answer (94861032e2fe2a9ffdba545f); francais: replay: no recorded answer (ff0e35c4d3e7e0de744d68e6)
- **1.1.1** — Pertinence des textes alternatifs proposés (relecture humaine)
- **1.3.1** — Structure et relations au-delà des étiquettes de formulaire
- **2.4.3** — Ordre de focus cohérent au-delà des parcours testés
- **2.4.7** — Focus visible (jugé par l'auditor vision seulement si une clé API est configurée)
- **3.3.1 / 3.3.3** — Messages d'erreur compréhensibles et suggestions de correction
- **1.4.4** — Agrandissement du texte à 200 % sur toutes les pages (seul le parcours testé l'est, à 320 px)

<details><summary>Journal de l'agent</summary>

```
graph        enter              {"state": "LOCATE"}
locator      located            {"finding": "button-name-a7a7ab40", "file": "site/index.html", "line": 20, "how": "found by id"}
locator      located            {"finding": "html-has-lang-0a5cbe7a", "file": "site/index.html", "line": 2, "how": "<html> of this page's file"}
locator      needs_human        {"finding": "image-alt-be39da25", "file": null, "line": null, "how": "10 matches by attribute src: ambiguous"}
locator      located            {"finding": "image-alt-636b36d7", "file": "site/index.html", "line": 39, "how": "found by class in this page's file"}
locator      located            {"finding": "label-14d7afb4", "file": "site/index.html", "line": 59, "how": "found by id in this page's file"}
locator      located            {"finding": "label-61bbad6d", "file": "site/index.html", "line": 61, "how": "found by id in this page's file"}
locator      located            {"finding": "link-name-5953d808", "file": "site/index.html", "line": 30, "how": "found by attribute href in this page's file"}
locator      located            {"finding": "lang-mismatch-45335d84", "file": "site/index.html", "line": 2, "how": "<html> of this page's file"}
locator      located            {"finding": "dir-missing-39690660", "file": "site/index.html", "line": 2, "how": "<html> of this page's file"}
locator      located            {"finding": "color-contrast-b440ec99", "file": "site/style.css", "line": 13, "how": "css rule for element class"}
locator      located            {"finding": "color-contrast-ed883e1e", "file": "site/style.css", "line": 12, "how": "css rule for element class"}
locator      located            {"finding": "image-alt-3999fbde", "file": "site/fr.html", "line": 29, "how": "found by class in this page's file"}
locator      located            {"finding": "label-206e62e2", "file": "site/fr.html", "line": 43, "how": "found by id in this page's file"}
locator      located            {"finding": "label-d54b9164", "file": "site/fr.html", "line": 45, "how": "found by id in this page's file"}
locator      located            {"finding": "link-name-cd98022f", "file": "site/fr.html", "line": 24, "how": "found by attribute href in this page's file"}
locator      located            {"finding": "line-height-tight-51ff5cb3", "file": "site/index.html", "line": 45, "how": "source search"}
locator      located            {"finding": "line-height-tight-f33b1c9f", "file": "site/index.html", "line": 46, "how": "source search"}
locator      located            {"finding": "line-height-tight-c92b1cec", "file": "site/index.html", "line": 48, "how": "source search"}
locator      needs_human        {"finding": "line-height-tight-fa3ccd72", "file": null, "line": null, "how": "source search"}
locator      needs_human        {"finding": "name-missing-f4bed292", "file": null, "line": null, "how": "source search (walker)"}
locator      located            {"finding": "status-not-announced-8a3d258b", "file": "site/index.html", "line": 63, "how": "source search (walker)"}
locator      needs_human        {"finding": "name-missing-5b4815fd", "file": null, "line": null, "how": "source search (walker)"}
locator      located            {"finding": "status-not-announced-a1201c18", "file": "site/fr.html", "line": 47, "how": "source search (walker)"}
triage       triage_llm_failed  {"error": "replay: no recorded answer (18cbb616ff01cda7010587bd)"}
graph        exit               {"state": "LOCATE", "next": "FIX", "seconds": 0.02}
graph        enter              {"state": "FIX"}
fixer        file_fixed         {"file": "site/index.html", "backend": "rules+llm", "edits": 4, "rejected": 0, "skipped": 6}
fixer        file_fixed         {"file": "site/style.css", "backend": "rules", "edits": 2, "rejected": 0, "skipped": 0}
fixer        file_fixed         {"file": "site/fr.html", "backend": "rules+llm", "edits": 3, "rejected": 0, "skipped": 2}
graph        exit               {"state": "FIX", "next": "VERIFY", "seconds": 0.03}
graph        enter              {"state": "VERIFY"}
perceiver    page               {"page": "accueil", "violations": 3, "lang_issues": 0, "unreachable": 0, "tab_stops": 40, "reading": 4, "duration_s": 2.5}
perceiver    page               {"page": "francais", "violations": 2, "lang_issues": 0, "unreachable": 0, "tab_stops": 21, "reading": 0, "duration_s": 2.43}
walker       walk               {"page": "francais", "persona": "attention", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "francais", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "francais", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "francais", "persona": "blind", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "accueil", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "accueil", "persona": "attention", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "accueil", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "accueil", "persona": "blind", "driver": "scripted", "success": true, "steps": 39, "findings": []}
perceiver    page               {"page": "accueil", "violations": 3, "lang_issues": 0, "unreachable": 0, "tab_stops": 40, "reading": 4, "duration_s": 2.61}
perceiver    page               {"page": "francais", "violations": 2, "lang_issues": 0, "unreachable": 0, "tab_stops": 21, "reading": 0, "duration_s": 2.43}
walker       walk               {"page": "francais", "persona": "attention", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "francais", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "francais", "persona": "blind", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "francais", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 23, "findings": []}
walker       walk               {"page": "accueil", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "accueil", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "accueil", "persona": "attention", "driver": "scripted", "success": true, "steps": 39, "findings": []}
walker       walk               {"page": "accueil", "persona": "blind", "driver": "scripted", "success": true, "steps": 39, "findings": []}
verifier     verified           {"kept": 9, "dropped": 0, "evaluations": 2, "seconds": 24.5}
graph        exit               {"state": "VERIFY", "next": "RETRY", "seconds": 24.49}
graph        enter              {"state": "RETRY"}
graph        exit               {"state": "RETRY", "next": "REPORT", "seconds": 0.0}
graph        enter              {"state": "REPORT"}
narrator     narration_llm_failed {"page": "accueil", "error": "replay: no recorded answer (4868b8618549dda067d1a6b8)"}
narrator     narration_llm_failed {"page": "francais", "error": "replay: no recorded answer (c22b7c6884883d4d95f605fb)"}
orchestrator amira              {"pages": ["accueil", "francais"], "sources": ["template", "template"]}
```
</details>

<sub>A11y Agent · Playwright + axe-core · garde-fous Babel · vérificateur séparé · sans LLM (règles déterministes). Rien n'est fusionné automatiquement. · Licence team · club-horizon · valable jusqu'au 2026-12-16</sub>