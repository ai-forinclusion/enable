## ♿ A11y Agent — correctifs d'accessibilité vérifiés

**15 problème(s) corrigé(s) et vérifié(s)** sur 16 détecté(s) automatiquement · 1 laissé(s) à un humain · vérification en 35.5 s (2 build(s) + re-scan).

> Ces chiffres ne mesurent que ce que les outils automatiques savent tester. Conformité : **non déterminée, audit complet requis.**

### Avant / après (mesuré)

| Page | Erreurs axe | dont critiques | Langue / sens | Cliquables hors clavier | Arrêts Tab |
|---|---|---|---|---|---|
| `inscription` | 4 → **0** ✅ | 3 → **0** ✅ | 0 → **0** | 1 → **0** ✅ | 6 → **7** ✅ |
| `facture` | 3 → **0** ✅ | 3 → **0** ✅ | 2 → **0** ✅ | 0 → **0** | 7 → **7** |

### 🧑‍🦯 La vraie tâche, par persona (clavier seul)

| Page | Persona | Avant | Après |
|---|---|---|---|
| `inscription` | Aveugle (lecteur d'écran) | ❌ bloquée (5 touches) — bloquée à l'étape « Numéro de CIN » : champ sans nom pour le lecteur d'écran | ✅ réussie (11 touches) · confirmation annoncée |
| `inscription` | Clavier seul | ❌ bloquée (16 touches) — bloquée à l'étape « Valider l'inscription » : jamais atteint avec Tab | ✅ réussie (11 touches) |
| `inscription` | Malvoyant (200 %, 320 px) | ❌ bloquée (16 touches) — bloquée à l'étape « Valider l'inscription » : jamais atteint avec Tab | ✅ réussie (11 touches) |
| `inscription` | Attention / dyslexie (animations réduites) | ❌ bloquée (16 touches) · 3 gêne(s) : animation en boucle, interligne serré, texte justifié — bloquée à l'étape « Valider l'inscription » : jamais atteint avec Tab | ✅ réussie (11 touches) · 1 gêne(s) : animation en boucle |
| `facture` | Aveugle (lecteur d'écran) | ❌ bloquée (5 touches) — bloquée à l'étape « المبلغ » : champ sans nom pour le lecteur d'écran | ✅ réussie (21 touches) · confirmation annoncée |
| `facture` | Clavier seul | ❌ bloquée (17 touches) — bloquée à l'étape « leave_dialog » : piège clavier, impossible de quitter la fenêtre | ✅ réussie (21 touches) |
| `facture` | Malvoyant (200 %, 320 px) | ❌ bloquée (17 touches) — bloquée à l'étape « leave_dialog » : piège clavier, impossible de quitter la fenêtre | ✅ réussie (21 touches) |
| `facture` | Attention / dyslexie (animations réduites) | ❌ bloquée (17 touches) · aucune gêne mesurée — bloquée à l'étape « leave_dialog » : piège clavier, impossible de quitter la fenêtre | ✅ réussie (21 touches) · aucune gêne mesurée |

_Pilote des parcours : scripted (rejeu déterministe des étapes, sans LLM). La réussite est vérifiée par le code (texte de confirmation), jamais par le modèle._

### 🎯 Priorités pour l'utilisateur

**5 bloquant(s)** · 6 gênant(s) · 3 mineur(s) — « bloquant » = un parcours de persona a échoué dessus (mesuré).

| # | Niveau | Problème | Où | Pourquoi ça compte |
|---|---|---|---|---|
| 1 | bloquant | `clickable-not-focusable` | `demo-app/src/pages/Inscription.tsx:51` | Impossible de valider le formulaire d'inscription en utilisant uniquement le clavier. |
| 2 | bloquant | `keyboard-trap` | `demo-app/src/components/Modal.tsx:25` | Impossible de quitter la fenêtre ou d'en sortir avec la touche Échap ou le clavier. |
| 3 | bloquant | `clickable-not-focusable` | `demo-app/src/components/Modal.tsx:26` | Impossible d'atteindre le bouton de fermeture avec la navigation au clavier. |
| 4 | bloquant | `label` | `demo-app/src/pages/Inscription.tsx:36` | Une personne non-voyante ne peut pas savoir ce qu'il faut saisir dans ce champ d'inscription. |
| 5 | bloquant | `label` | `demo-app/src/pages/Facture.tsx:33` | Une personne non-voyante ne peut pas identifier le champ à remplir pour la facture. |
| 6 | gênant | `button-name` | `demo-app/src/App.tsx:12` | Le lecteur d'écran ne peut pas annoncer l'action de ce bouton sans texte. |
| 7 | gênant | `lang-mismatch` | `demo-app/src/pages/Facture.tsx:22` | Le lecteur d'écran lit le texte en arabe avec un accent français totalement incompréhensible. |
| 8 | gênant | `color-contrast` | `demo-app/src/index.css:15` | L'explication sous le champ est difficile à lire pour une personne ayant une faible vision. |

_Niveaux mesurés par les parcours ; ordre et explications proposés par l'IA, vérifiés (aucun bloquant déclassé)._

### ✅ Correctifs gardés (14)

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

#### `demo-app/src/index.css` — text-justified
- **Qui était bloqué :** Texte justifié : les espaces irréguliers créent des « rivières » qui gênent la lecture (dyslexie).
- **WCAG :** 1.4.8 · pages : inscription
- **Preuve :** avant, `text-justified` sur `src/pages/Inscription.tsx:49` ; après re-scan : `text-justified-6c6d17ea` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/index.css
+++ b/demo-app/src/index.css
@@ -26,4 +26,4 @@
 .ticker { overflow: hidden; white-space: nowrap; background: #fff7e0; color: #6b4e00; border-radius: 8px; padding: 6px 0; margin: 0 0 12px; font-size: 14px; }
 .ticker span { display: inline-block; padding-left: 100%; animation: defile 18s linear infinite; }
 @keyframes defile { to { transform: translateX(-100%); } }
-.notice { text-align: justify; line-height: 1.1; font-size: 15px; color: #33464f; margin-top: 14px; }
+.notice { text-align: start; line-height: 1.1; font-size: 15px; color: #33464f; margin-top: 14px; }
```

#### `demo-app/src/index.css` — line-height-tight
- **Qui était bloqué :** Interligne de 1.10 : les lignes se mélangent (recommandé : 1,5).
- **WCAG :** 1.4.8 · pages : inscription
- **Preuve :** avant, `line-height-tight` sur `src/pages/Inscription.tsx:49` ; après re-scan : `line-height-tight-a459e1e3` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/index.css
+++ b/demo-app/src/index.css
@@ -26,4 +26,4 @@
 .ticker { overflow: hidden; white-space: nowrap; background: #fff7e0; color: #6b4e00; border-radius: 8px; padding: 6px 0; margin: 0 0 12px; font-size: 14px; }
 .ticker span { display: inline-block; padding-left: 100%; animation: defile 18s linear infinite; }
 @keyframes defile { to { transform: translateX(-100%); } }
-.notice { text-align: justify; line-height: 1.1; font-size: 15px; color: #33464f; margin-top: 14px; }
+.notice { text-align: justify; line-height: 1.5; font-size: 15px; color: #33464f; margin-top: 14px; }
```

#### `demo-app/src/pages/Inscription.tsx` — label
- **Qui était bloqué :** Personne aveugle : le champ est annoncé « zone de texte » sans nom
- **WCAG :** 4.1.2 Nom, rôle et valeur · pages : inscription
- **Preuve :** avant, `label` sur `src/pages/Inscription.tsx:36` ; après re-scan : `label-ddedb95a` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/pages/Inscription.tsx
+++ b/demo-app/src/pages/Inscription.tsx
@@ -32,8 +32,8 @@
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
- **Preuve :** avant, `clickable-not-focusable` sur `src/pages/Inscription.tsx:51` ; après re-scan : `clickable-not-focusable-d3285b56` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

```diff
--- a/demo-app/src/pages/Inscription.tsx
+++ b/demo-app/src/pages/Inscription.tsx
@@ -48,7 +48,7 @@
             PLANTED (advice only): a 40-word administrative sentence the simplifier should flag, never rewrite in code */}
         <p className="notice">Conformément aux dispositions réglementaires en vigueur relatives à l'organisation des études universitaires, toute inscription dont les informations s'avéreraient inexactes ou incomplètes après vérification par les services compétents de l'établissement sera considérée comme nulle et non avenue, sans préjudice d'éventuelles poursuites. Les données sont traitées par l'université pour la seule gestion de votre dossier.</p>
 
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
+      <img src="/img/facture-steg.svg" className="facture" alt="نموذج فاتورة الكهرباء والغاز" />
 
       <form className="form" onSubmit={(e) => { e.preventDefault(); payer() }}>
         <label htmlFor="reference">مرجع الفاتورة</label>
```

#### `demo-app/src/components/Modal.tsx` — keyboard-trap
- **Qui était bloqué :** Piège clavier : Échap ne ferme pas la fenêtre et Tab tourne en boucle à l'intérieur.
- **WCAG :** 2.1.2 Pas de piège au clavier · pages : facture
- **Preuve :** avant, `keyboard-trap` sur `src/components/Modal.tsx:25` ; après re-scan : `keyboard-trap-83194c8e` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`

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
- **Preuve :** avant, `status-not-announced` sur `src/pages/Inscription.tsx:54` ; après re-scan : `status-not-announced-71981fc8` absent ✅
- **Vérifications :** build ok · aucune nouvelle erreur ok · mise en page ±4 px ok · critique IA ✅ approuvé · correcteur `rules`
- **Découvert en 2e passe :** cette étape n'était atteignable qu'après les premiers correctifs.

```diff
--- a/demo-app/src/pages/Inscription.tsx
+++ b/demo-app/src/pages/Inscription.tsx
@@ -51,7 +51,7 @@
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

### 👤 À traiter par un humain (1)

- [ ] `motion-ignores-reduce` · `demo-app/src/pages/Inscription.tsx:29` · WCAG 2.2.2 — moving content: needs a pause control or a reduced-motion style, a design choice: human fix

📄 [Brouillon de déclaration d'accessibilité (RGAA + tableau ACR)](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-12/.a11y/evidence/statement.md) · 🔊 [aperçu vocal (à télécharger et ouvrir)](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-12/.a11y/evidence/voice-preview.html) · 🖼️ captures `inscription` [avant](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-12/.a11y/evidence/inscription.png) / [après](https://github.com/ai-forinclusion/enable/blob/a11y-fix/pr-12/.a11y/evidence/after-inscription.png)

### 🎙️ Amira raconte (persona aveugle, à la première personne)

**`inscription`** — Avant, j'ai été bloquée sur « inscription » : « Numéro de CIN » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. Après le correctif, j'ai terminé seule en 11 touches et on m'a annoncé la confirmation.

> قبل، تبلوكيت في « inscription »، القارئ متاعي ما قاللي شنوّة نعمّر. بعد التصليح، كمّلت وحدي في 11 ضغطات وسمعت التأكيد.

**`facture`** — Avant, j'ai été bloquée sur « facture » : « المبلغ » est affiché mais le lecteur d'écran n'expose aucun textbox portant ce nom. Après le correctif, j'ai terminé seule en 21 touches et on m'a annoncé la confirmation.

> قبل، تبلوكيت في « facture »، القارئ متاعي ما قاللي شنوّة نعمّر. بعد التصليح، كمّلت وحدي في 21 ضغطات وسمعت التأكيد.

_Récit construit uniquement sur les faits mesurés par le parcours (réussite, touches, annonces). Modèle de texte fixe, sans IA._

### 💡 Suggestions de simplification (persona attention / dyslexie)

> Conseil seulement : l'agent **ne modifie pas** vos textes. Le choix des mots vous appartient, et une phrase raccourcie peut perdre un sens juridique. Relisez chaque proposition.

**Je pense qu'on peut simplifier ce passage** (`src/pages/Inscription.tsx:49`) : phrase la plus longue : 40 mots (2 phrase(s), 53 mots en tout). Visez 15 mots par phrase au plus, une idée par phrase.

> Conformément aux dispositions réglementaires en vigueur relatives à l'organisation des études universitaires, toute inscription dont les informations s'avéreraient inexactes ou incomplètes après vérification par les services compétents de l'établissement sera considérée comme nulle et non avenue, sans préjudice d'éventuelles poursuites. Les données sont traitées par l'université pour la seule gestion de votre dossier.

Proposition (rédigée par l'IA, toutes les informations conservées selon elle, à vérifier) :

> Les règles de l'université s'appliquent. Les services de l'établissement vérifient vos informations. Vos informations sont-elles fausses ou incomplètes ? Alors votre inscription sera annulée. L'université peut aussi vous poursuivre en justice. L'université utilise vos données uniquement pour gérer votre dossier.

### 🔍 Non vérifié automatiquement

- **Auditeur vision (qualité des alt, focus visible, ordre RTL)** — non exécuté (failed) : inscription: groq: LLMFailed: HTTP 413: {"error":{"message":"Request too large for model `qwen/qwen3.8-27b` in organization `org_01m9nhfdzjey282yfzs9h865wm` service tier `on_demand` on input tokens pe
- **1.1.1** — Pertinence des textes alternatifs proposés (relecture humaine)
- **1.3.1** — Structure et relations au-delà des étiquettes de formulaire
- **2.4.3** — Ordre de focus cohérent au-delà des parcours testés
- **2.4.7** — Focus visible (jugé par l'auditor vision seulement si une clé API est configurée)
- **3.3.1 / 3.3.3** — Messages d'erreur compréhensibles et suggestions de correction
- **1.4.4** — Agrandissement du texte à 200 % sur toutes les pages (seul le parcours testé l'est, à 320 px)

<details><summary>Journal de l'agent</summary>

```
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "attention", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": true, "steps": 21, "findings": ["status-not-announced"]}
verifier     verified           {"kept": 12, "dropped": 0, "evaluations": 2, "seconds": 35.3}
graph        exit               {"state": "VERIFY", "next": "RETRY", "seconds": 35.55}
graph        enter              {"state": "RETRY"}
locator      located            {"finding": "status-not-announced-71981fc8", "file": "demo-app/src/pages/Inscription.tsx", "line": 54, "how": "data-src (walker)"}
locator      located            {"finding": "status-not-announced-fced3033", "file": "demo-app/src/pages/Facture.tsx", "line": 41, "how": "data-src (walker)"}
orchestrator pass2_findings     {"findings": ["status-not-announced-71981fc8", "status-not-announced-fced3033"]}
orchestrator retry              {"findings": ["status-not-announced-71981fc8", "status-not-announced-fced3033"]}
graph        exit               {"state": "RETRY", "next": "FIX", "seconds": 0.0}
graph        enter              {"state": "FIX"}
fixer        file_fixed         {"file": "demo-app/src/pages/Inscription.tsx", "backend": "rules", "edits": 1, "rejected": 0, "skipped": 0}
fixer        file_fixed         {"file": "demo-app/src/pages/Facture.tsx", "backend": "rules", "edits": 1, "rejected": 0, "skipped": 0}
graph        exit               {"state": "FIX", "next": "VERIFY", "seconds": 45.55}
graph        enter              {"state": "VERIFY"}
perceiver    page               {"page": "inscription", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "reading": 1, "duration_s": 2.48}
perceiver    page               {"page": "facture", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "reading": 0, "duration_s": 2.5}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "attention", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "attention", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": true, "steps": 21, "findings": []}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
verifier     llm_ok             {"schema": "CriticVerdict", "attempt": 1, "tokens": 0, "provider": "replay", "model": "qwen/qwen3.8-27b", "usd": 0.0}
perceiver    page               {"page": "inscription", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "reading": 1, "duration_s": 2.52}
perceiver    page               {"page": "facture", "violations": 0, "lang_issues": 0, "unreachable": 0, "tab_stops": 7, "reading": 0, "duration_s": 2.5}
walker       walk               {"page": "inscription", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "attention", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "inscription", "persona": "blind", "driver": "scripted", "success": true, "steps": 11, "findings": []}
walker       walk               {"page": "facture", "persona": "keyboard", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "low_vision", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "attention", "driver": "scripted", "success": true, "steps": 21, "findings": []}
walker       walk               {"page": "facture", "persona": "blind", "driver": "scripted", "success": true, "steps": 21, "findings": []}
verifier     verified           {"kept": 14, "dropped": 0, "evaluations": 2, "seconds": 35.5}
graph        exit               {"state": "VERIFY", "next": "RETRY", "seconds": 71.06}
graph        enter              {"state": "RETRY"}
graph        exit               {"state": "RETRY", "next": "REPORT", "seconds": 0.0}
graph        enter              {"state": "REPORT"}
narrator     llm_ok             {"schema": "Story", "attempt": 1, "tokens": 549, "provider": "groq", "model": "qwen/qwen3.8-27b", "usd": 0.0}
narrator     narration_refused  {"page": "inscription", "reason": "number or wording not in the facts"}
narrator     llm_ok             {"schema": "Story", "attempt": 1, "tokens": 624, "provider": "groq", "model": "qwen/qwen3.8-27b", "usd": 0.0}
narrator     narration_refused  {"page": "facture", "reason": "number or wording not in the facts"}
orchestrator amira              {"pages": ["inscription", "facture"], "sources": ["template", "template"]}
```
</details>

<sub>A11y Agent · Playwright + axe-core · garde-fous Babel · vérificateur séparé · qwen/qwen3.8-27b (8 appels groq) · 27 réponses IA rejouées depuis .a11y/llm-cache (enregistrées lors d'un run précédent). Rien n'est fusionné automatiquement. · Licence team · ai-forinclusion · valable jusqu'au 2027-12-12</sub>