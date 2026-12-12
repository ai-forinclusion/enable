## ♿ A11y Agent — correctifs d'accessibilité vérifiés

**13 problème(s) corrigé(s) et vérifié(s)** sur 13 détecté(s) automatiquement · 0 laissé(s) à un humain · vérification en 28.9 s (2 build(s) + re-scan).

> Ces chiffres ne mesurent que ce que les outils automatiques savent tester. Conformité : **non déterminée, audit complet requis.**

### Avant / après (mesuré)

| Page | Erreurs axe | dont critiques | Langue / sens | Cliquables hors clavier | Arrêts Tab |
|---|---|---|---|---|---|
| `inscription` | 4 → **0** ✅ | 3 → **0** ✅ | 0 → **0** | 1 → **0** ✅ | 6 → **7** ✅ |
| `facture` | 3 → **0** ✅ | 3 → **0** ✅ | 2 → **0** ✅ | 0 → **0** | 7 → **7** |

### 🧑‍🦯 La vraie tâche, par persona (clavier seul)

| Page | Persona | Avant | Après |
|---|---|---|---|
| `inscription` | Aveugle (lecteur d'écran) | ❌ bloquée (5 touches) — « Numéro de CIN » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. | ✅ réussie (11 touches) · confirmation annoncée |
| `inscription` | Clavier seul | ❌ bloquée (16 touches) — « Valider l'inscription » ne reçoit jamais le focus avec Tab. | ✅ réussie (11 touches) |
| `inscription` | Malvoyant (200 %, 320 px) | ❌ bloquée (16 touches) — « Valider l'inscription » ne reçoit jamais le focus avec Tab. | ✅ réussie (11 touches) |
| `facture` | Aveugle (lecteur d'écran) | ❌ bloquée (5 touches) — « المبلغ » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. | ✅ réussie (21 touches) · confirmation annoncée |
| `facture` | Clavier seul | ❌ bloquée (17 touches) — Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur. | ✅ réussie (18 touches) |
| `facture` | Malvoyant (200 %, 320 px) | ❌ bloquée (17 touches) — Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur. | ✅ réussie (18 touches) |

_Pilote des parcours : scripted (rejeu déterministe des étapes, sans LLM). La réussite est vérifiée par le code (texte de confirmation), jamais par le modèle._

### ✅ Correctifs gardés (12)

#### `demo-app/src/App.tsx` — button-name
- **Qui était bloqué :** Personne aveugle : le bouton est annoncé « bouton » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : inscription, facture
- **Preuve :** avant, `button-name` sur `src/App.tsx:12` ; après re-scan : `button-name-ee76ce20` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `llm`

```diff
--- a/demo-app/src/App.tsx
+++ b/demo-app/src/App.tsx
@@ -9,7 +9,7 @@
         <Link to="/inscription">Inscription universitaire</Link>
         <Link to="/facture">دفع فاتورة</Link>
         {/* PLANTED barrier: icon-only button with no accessible name */}
-        <button type="button" className="icon-btn" onClick={() => alert('Aucune notification')}>
+        <button type="button" className="icon-btn" aria-label="Notifications" onClick={() => alert('Aucune notification')}>
           <svg width="22" height="22" viewBox="0 0 24 24" fill="#fff"><path d="M12 22a2.5 2.5 0 0 0 2.5-2.5h-5A2.5 2.5 0 0 0 12 22Zm7-6V11a7 7 0 0 0-5.5-6.84V3a1.5 1.5 0 0 0-3 0v1.16A7 7 0 0 0 5 11v5l-2 2v1h18v-1Z"/></svg>
         </button>
       </nav>
```

#### `demo-app/src/index.css` — color-contrast
- **Qui était bloqué :** Personne malvoyante : texte trop pâle pour être lu
- **WCAG :** 1.4.3 Contraste (minimum) · pages : inscription
- **Preuve :** avant, `color-contrast` sur `demo-app/src/pages/Inscription.tsx:34` ; après re-scan : `color-contrast-9ef57d37` absent ✅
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

#### `demo-app/src/pages/Inscription.tsx` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : inscription
- **Preuve :** avant, `label` sur `src/pages/Inscription.tsx:33` ; après re-scan : `label-4f5c7b9d` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/pages/Inscription.tsx
+++ b/demo-app/src/pages/Inscription.tsx
@@ -29,8 +29,8 @@
         <label htmlFor="nom">Nom et prénom</label>
         <input id="nom" value={nom} onChange={(e) => setNom(e.target.value)} autoComplete="name" />
 
-        <div className="lbl">Numéro de CIN</div>
-        <input value={cin} onChange={(e) => setCin(e.target.value)} inputMode="numeric" maxLength={8} />
+        <label className="lbl" htmlFor="numero-de-cin">Numéro de CIN</label>
+        <input id="numero-de-cin" value={cin} onChange={(e) => setCin(e.target.value)} inputMode="numeric" maxLength={8} />
         <p className="hint">8 chiffres, tels qu'ils figurent au recto de la carte.</p>
 
         <label htmlFor="faculte">Faculté</label>
```

#### `demo-app/src/pages/Inscription.tsx` — clickable-not-focusable
- **Qui était bloqué :** Personne au clavier seul ou aveugle : l'élément ne reçoit jamais le focus, l'action est impossible
- **WCAG :** 2.1.1 Clavier, 4.1.2 Nom, rôle et valeur · pages : inscription
- **Preuve :** avant, `clickable-not-focusable` sur `src/pages/Inscription.tsx:44` ; après re-scan : `clickable-not-focusable-c4901f6b` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/pages/Inscription.tsx
+++ b/demo-app/src/pages/Inscription.tsx
@@ -41,7 +41,7 @@
           <option value="flsh">Faculté des lettres</option>
         </select>
 
-        <div className="btn" onClick={envoyer}>Valider l'inscription</div>
+        <button type="button" className="btn" onClick={envoyer}>Valider l'inscription</button>
       </form>
 
       <p className="resultat">{message}</p>
```

#### `demo-app/src/pages/Inscription.tsx` — image-alt
- **Qui était bloqué :** Personne aveugle (lecteur d'écran) : l'image n'est pas décrite
- **WCAG :** 1.1.1 Contenu non textuel · pages : inscription
- **Preuve :** avant, `image-alt` sur `src/pages/Inscription.tsx:21` ; après re-scan : `image-alt-f962f8d6` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `llm`

```diff
--- a/demo-app/src/pages/Inscription.tsx
+++ b/demo-app/src/pages/Inscription.tsx
@@ -18,7 +18,7 @@
   return (
     <main className="card">
       <header className="brand">
-        <img src="/img/logo.svg" className="logo" />
+        <img src="/img/logo.svg" className="logo" alt="Logo de l'Université El Amal" />
         <div>
           <h1>Inscription universitaire 2026-2027</h1>
           <p className="sub">Université El Amal — site de démonstration</p>
```

#### `demo-app/src/pages/Facture.tsx` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : facture
- **Preuve :** avant, `label` sur `src/pages/Facture.tsx:33` ; après re-scan : `label-9d9b35bd` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/pages/Facture.tsx
+++ b/demo-app/src/pages/Facture.tsx
@@ -29,8 +29,8 @@
         <label htmlFor="reference">مرجع الفاتورة</label>
         <input id="reference" value={reference} onChange={(e) => setReference(e.target.value)} inputMode="numeric" maxLength={12} />
 
-        <div className="lbl">المبلغ (د.ت)</div>
-        <input value={montant} onChange={(e) => setMontant(e.target.value)} inputMode="decimal" />
+        <label className="lbl" htmlFor="facture-33">المبلغ (د.ت)</label>
+        <input id="facture-33" value={montant} onChange={(e) => setMontant(e.target.value)} inputMode="decimal" />
 
         <button type="button" className="link" onClick={() => setOuvert(true)}>اقرأ شروط الدفع</button>
         <p className="hint">{accord ? 'وافقت على الشروط ✓' : 'لازم توافق على الشروط قبل الدفع.'}</p>
```

#### `demo-app/src/pages/Facture.tsx` — dir-missing, lang-mismatch
- **Qui était bloqué :** Personne aveugle : le texte arabe est lu avec une voix française
- **WCAG :** 1.3.2 Ordre séquentiel logique, 3.1.1 Langue de la page · pages : facture
- **Preuve :** avant, `lang-mismatch` sur `src/pages/Facture.tsx:22` ; après re-scan : `lang-mismatch-1c0f1784` absent ✅, `dir-missing-9039f429` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/pages/Facture.tsx
+++ b/demo-app/src/pages/Facture.tsx
@@ -19,7 +19,7 @@
   }
 
   return (
-    <main className="card rtl">
+    <main lang="ar" dir="rtl" className="card rtl">
       <h1>دفع فاتورة الكهرباء والغاز</h1>
       <p className="sub">ادفع فاتورتك من غير ما تتنقل.</p>
```

#### `demo-app/src/pages/Facture.tsx` — image-alt
- **Qui était bloqué :** Personne aveugle (lecteur d'écran) : l'image n'est pas décrite
- **WCAG :** 1.1.1 Contenu non textuel · pages : facture
- **Preuve :** avant, `image-alt` sur `src/pages/Facture.tsx:26` ; après re-scan : `image-alt-103747aa` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `llm`

```diff
--- a/demo-app/src/pages/Facture.tsx
+++ b/demo-app/src/pages/Facture.tsx
@@ -23,7 +23,7 @@
       <h1>دفع فاتورة الكهرباء والغاز</h1>
       <p className="sub">ادفع فاتورتك من غير ما تتنقل.</p>
 
-      <img src="/img/facture-steg.svg" className="facture" />
+      <img src="/img/facture-steg.svg" className="facture" alt="شعار فاتورة الكهرباء والغاز" />
 
       <form className="form" onSubmit={(e) => { e.preventDefault(); payer() }}>
         <label htmlFor="reference">مرجع الفاتورة</label>
```

#### `demo-app/src/components/Modal.tsx` — keyboard-trap
- **Qui était bloqué :** Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur.
- **WCAG :** 2.1.2 Pas de piège au clavier · pages : facture
- **Preuve :** avant, `keyboard-trap` sur `src/components/Modal.tsx:25` ; après re-scan : `keyboard-trap-83194c8e` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ⚠️ indisponible (replay: no recorded answer (3f3d2bae40c56b9af86dfc89)), correctif par règle gardé sur les seules mesures · correcteur `rules`

```diff
--- a/demo-app/src/components/Modal.tsx
+++ b/demo-app/src/components/Modal.tsx
@@ -22,7 +22,7 @@
 
   return (
     <div className="overlay">
-      <div className="modal" ref={box} onKeyDown={trap}>
+      <div className="modal" ref={box} onKeyDown={(e) => { if (e.key === 'Escape') onClose(); else trap(e) }}>
         <div className="close" onClick={onClose}>×</div>
         <h2>{title}</h2>
         {children}
```

#### `demo-app/src/components/Modal.tsx` — clickable-not-focusable
- **Qui était bloqué :** Personne au clavier seul ou aveugle : l'élément ne reçoit jamais le focus, l'action est impossible
- **WCAG :** 2.1.1 Clavier, 2.1.2 Pas de piège au clavier · pages : facture
- **Preuve :** avant, `clickable-not-focusable` sur `src/components/Modal.tsx:26` ; après re-scan : `clickable-not-focusable-cc2bd71c` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/components/Modal.tsx
+++ b/demo-app/src/components/Modal.tsx
@@ -23,7 +23,7 @@
   return (
     <div className="overlay">
       <div className="modal" ref={box} onKeyDown={trap}>
-        <div className="close" onClick={onClose}>×</div>
+        <button type="button" className="close" onClick={onClose} aria-label="إغلاق">×</button>
         <h2>{title}</h2>
         {children}
       </div>
```

#### `demo-app/src/pages/Inscription.tsx` — status-not-announced
- **Qui était bloqué :** La confirmation s'affiche mais le lecteur d'écran ne l'annonce pas.
- **WCAG :** 4.1.3 · pages : inscription
- **Preuve :** avant, `status-not-announced` sur `src/pages/Inscription.tsx:47` ; après re-scan : `status-not-announced-80d03547` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`
- **Découvert en 2e passe :** cette étape n'était atteignable qu'après les premiers correctifs.

```diff
--- a/demo-app/src/pages/Inscription.tsx
+++ b/demo-app/src/pages/Inscription.tsx
@@ -44,7 +44,7 @@
         <div className="btn" onClick={envoyer}>Valider l'inscription</div>
       </form>
 
-      <p className="resultat">{message}</p>
+      <p role="status" className="resultat">{message}</p>
     </main>
   )
 }
```

#### `demo-app/src/pages/Facture.tsx` — status-not-announced
- **Qui était bloqué :** La confirmation s'affiche mais le lecteur d'écran ne l'annonce pas.
- **WCAG :** 4.1.3 · pages : facture
- **Preuve :** avant, `status-not-announced` sur `src/pages/Facture.tsx:41` ; après re-scan : `status-not-announced-fced3033` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`
- **Découvert en 2e passe :** cette étape n'était atteignable qu'après les premiers correctifs.

```diff
--- a/demo-app/src/pages/Facture.tsx
+++ b/demo-app/src/pages/Facture.tsx
@@ -38,7 +38,7 @@
         <button type="submit" className="btn">ادفع</button>
       </form>
 
-      <p className="resultat">{message}</p>
+      <p role="status" className="resultat">{message}</p>
 
       {ouvert && (
         <Modal title="شروط الدفع" onClose={() => setOuvert(false)}>
```

### 👤 À traiter par un humain (0)


📄 [Brouillon de déclaration d'accessibilité (RGAA + tableau ACR)](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-7/.a11y/evidence/statement.md) · 🔊 [aperçu vocal (à télécharger et ouvrir)](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-7/.a11y/evidence/voice-preview.html) · 🖼️ captures [avant](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-7/.a11y/evidence/facture.png) / [après](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-7/.a11y/evidence/after-facture.png)

### 🔍 Non vérifié automatiquement

- **Auditeur vision (qualité des alt, focus visible, ordre RTL)** — non exécuté (failed) : inscription: replay: no recorded answer (4fddd1661340b9d630d09f78); facture: replay: no recorded answer (e91617e35f07e5a4eadcb075)
- **1.1.1** — Pertinence des textes alternatifs proposés (relecture humaine)
- **1.3.1** — Structure et relations au-delà des étiquettes de formulaire
- **2.4.3** — Ordre de focus cohérent au-delà des parcours testés
- **2.4.7** — Focus visible (jugé par l'auditor vision seulement si une clé API est configurée)
- **3.3.1 / 3.3.3** — Messages d'erreur compréhensibles et suggestions de correction
- **1.4.4** — Agrandissement du texte à 200 % sur toutes les pages (seul le parcours testé l'est, à 320 px)

<details><summary>Journal de l'agent</summary>

```
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
perceiver    page               {"page": "inscription", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "duration_s": 1.69}
perceiver    page               {"page": "facture", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "duration_s": 1.61}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": true, "steps": 11, "findings": ["status-not-announced"]}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 18, "findings": []}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 18, "findings": []}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": true, "steps": 21, "findings": ["status-not-announced"]}
verifier     verified           {"kept": 10, "dropped": 0, "evaluations": 2, "seconds": 29.2}
orchestrator exit               {"state": "VERIFY", "next": "RETRY", "seconds": 29.23}
orchestrator enter              {"state": "RETRY"}
locator      located            {"finding": "status-not-announced-80d03547", "file": "demo-app/src/pages/Inscription.tsx", "line": 47, "how": "data-src (walker)"}
locator      located            {"finding": "status-not-announced-fced3033", "file": "demo-app/src/pages/Facture.tsx", "line": 41, "how": "data-src (walker)"}
orchestrator pass2_findings     {"findings": ["status-not-announced-80d03547", "status-not-announced-fced3033"]}
orchestrator retry              {"findings": ["status-not-announced-80d03547", "status-not-announced-fced3033"]}
orchestrator exit               {"state": "RETRY", "next": "FIX", "seconds": 0.0}
orchestrator enter              {"state": "FIX"}
fixer        file_fixed         {"file": "demo-app/src/pages/Inscription.tsx", "backend": "rules", "edits": 1, "rejected": 0, "skipped": 0}
fixer        file_fixed         {"file": "demo-app/src/pages/Facture.tsx", "backend": "rules", "edits": 1, "rejected": 0, "skipped": 0}
orchestrator exit               {"state": "FIX", "next": "VERIFY", "seconds": 4.08}
orchestrator enter              {"state": "VERIFY"}
perceiver    page               {"page": "inscription", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "duration_s": 1.65}
perceiver    page               {"page": "facture", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "duration_s": 1.65}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 18, "findings": []}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 18, "findings": []}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": true, "steps": 21, "findings": []}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "claude-sonnet-5-5"}
perceiver    page               {"page": "inscription", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "duration_s": 1.62}
perceiver    page               {"page": "facture", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "duration_s": 1.56}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 18, "findings": []}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 18, "findings": []}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": true, "steps": 21, "findings": []}
verifier     verified           {"kept": 12, "dropped": 0, "evaluations": 2, "seconds": 28.9}
orchestrator exit               {"state": "VERIFY", "next": "RETRY", "seconds": 58.12}
orchestrator enter              {"state": "RETRY"}
orchestrator exit               {"state": "RETRY", "next": "REPORT", "seconds": 0.0}
orchestrator enter              {"state": "REPORT"}
```
</details>

<sub>A11y Agent · Playwright + axe-core · garde-fous Babel · vérificateur séparé · 23 réponses IA rejouées depuis .a11y/llm-cache (enregistrées lors d'un run précédent). Rien n'est fusionné automatiquement.</sub>