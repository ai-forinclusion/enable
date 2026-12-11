## ♿ A11y Agent — S'inscrire à l'université / التسجيل في الجامعة

**Persona :** Étudiante aveugle, lecteur d'écran (NVDA), clavier uniquement

| | Avant | Après |
|---|---|---|
| Tâche réelle | ❌ **bloquée** (0/7 étapes) | ✅ **réussie** (7/7 étapes) |
| Erreurs détectées (axe-core + AR/FR) | 13 | 1 |
| Critères RGAA mesurés respectés | 2/11 | 10/11 |

**Vérificateur indépendant : ✅ ACCEPTÉ — relecture humaine des textes IA**

- ✅ Tâche « S'inscrire à l'université / التسجيل في الجامعة » réussie au clavier seul (7/7 étapes, confirmation annoncée).
- ✅ Aucune régression : 11 → 1 éléments en erreur axe.
- ✅ Rendu visuel inchangé pour les voyants : 0.00 % de pixels modifiés (seuil 0.5 %).

### 🔊 Ce que le lecteur d'écran annonce, touche Tab par touche Tab

| Tab | Avant | Après |
|---|---|---|
| 1 | zone de texte (sans nom) | « اللقب / Nom », zone de texte |
| 2 | zone de texte (sans nom) | « الاسم / Prénom », zone de texte |
| 3 | zone de texte (sans nom) | « رقم بطاقة التعريف / N° CIN », zone de texte |
| 4 | zone de texte (sans nom) | « البريد الإلكتروني / E-mail », zone de texte |
| 5 | zone de texte (sans nom) | « رقم الهاتف / Téléphone », zone de texte |
| 6 | liste déroulante (sans nom) | « الكلية / Faculté », liste déroulante |
| 7 | case à cocher (sans nom) | « نوافق على شروط التسجيل / J'accepte les conditions d'inscription », case à cocher |
| 8 | — (inaccessible au clavier) | « تأكيد التسجيل / Valider l'inscription », bouton |

### 🧭 Parcours « S'inscrire à l'université / التسجيل في الجامعة »

| Étape | Avant | Après |
|---|---|---|
| Saisir le nom | ❌ Le texte « اللقب / Nom » est affiché, mais il n'est pas relié au champ : le lecteur d'écran annonce « champ de texte » sans nom. | ✅ |
| Saisir le prénom | ❌ Le texte « الاسم / Prénom » est affiché, mais il n'est pas relié au champ : le lecteur d'écran annonce « champ de texte » sans nom. | ✅ |
| Saisir le N° CIN | ❌ Le texte « رقم بطاقة التعريف / N° CIN » est affiché, mais il n'est pas relié au champ : le lecteur d'écran annonce « champ de texte » sans nom. | ✅ |
| Saisir l'e-mail | ❌ Le texte « البريد الإلكتروني / E-mail » est affiché, mais il n'est pas relié au champ : le lecteur d'écran annonce « champ de texte » sans nom. | ✅ |
| Choisir la faculté | ❌ Le texte « الكلية / Faculté » est affiché, mais il n'est pas relié au champ : le lecteur d'écran annonce « liste déroulante » sans nom. | ✅ |
| Accepter les conditions | ❌ Le texte « نوافق على شروط التسجيل / J'accepte les conditions d'inscription » est affiché, mais il n'est pas relié au champ : le lecteur d'écran annonce « case à cocher » sans nom. | ✅ |
| Valider l'inscription | ❌ Le bouton « تأكيد التسجيل / Valider l'inscription » est un &lt;div> cliquable : pas de rôle bouton, pas de focus clavier. | ✅ |
| Confirmation annoncée par le lecteur d'écran | ❌ La confirmation n'apparaît jamais : la tâche n'a pas pu être terminée. | ✅ |

### 🛠️ Corrections (11 sûres, 2 à relire)

- 🟢 **RGAA 8.3, 8.10** · WCAG 3.1.1 · _règle_ — Langue et sens de lecture déclarés sur &lt;html> (lang="ar" dir="rtl") : NVDA/JAWS lisent l'arabe avec une voix arabe.
  ```diff
  - <html>
  + <html lang="ar" dir="rtl">
  ```
- 🟢 **RGAA 8.7** · WCAG 3.1.2 · _règle_ — 4 passage(s) en français marqué(s) lang="fr" : le lecteur d'écran change de voix au bon moment.
  ```diff
  - <div class="…">
  + <div class="…" lang="fr">
  ```
- 🟢 **RGAA 11.1** · WCAG 1.3.1 / 4.1.2 · _règle_ — Champ relié à son étiquette visible « اللقب / Nom ».
  ```diff
  - <input type="text" id="nom" autocomplete="family-name">
  + <input type="text" id="nom" autocomplete="family-name" aria-labelledby="lbl-nom">
  ```
- 🟢 **RGAA 11.1** · WCAG 1.3.1 / 4.1.2 · _règle_ — Champ relié à son étiquette visible « الاسم / Prénom ».
  ```diff
  - <input type="text" id="prenom" autocomplete="given-name">
  + <input type="text" id="prenom" autocomplete="given-name" aria-labelledby="lbl-prenom">
  ```
- 🟢 **RGAA 11.1** · WCAG 1.3.1 / 4.1.2 · _règle_ — Champ relié à son étiquette visible « رقم بطاقة التعريف / N° CIN ».
  ```diff
  - <input type="text" id="cin" inputmode="numeric" maxlength="8">
  + <input type="text" id="cin" inputmode="numeric" maxlength="8" aria-labelledby="lbl-cin">
  ```
- 🟢 **RGAA 11.1** · WCAG 1.3.1 / 4.1.2 · _règle_ — Champ relié à son étiquette visible « البريد الإلكتروني / E-mail ».
  ```diff
  - <input type="email" id="email" autocomplete="email">
  + <input type="email" id="email" autocomplete="email" aria-labelledby="lbl-email">
  ```
- 🟢 **RGAA 11.1** · WCAG 1.3.1 / 4.1.2 · _règle_ — Champ relié à son étiquette visible « رقم الهاتف / Téléphone ».
  ```diff
  - <input type="tel" id="tel" autocomplete="tel">
  + <input type="tel" id="tel" autocomplete="tel" aria-labelledby="lbl-tel">
  ```
- 🟢 **RGAA 11.1** · WCAG 1.3.1 / 4.1.2 · _règle_ — Champ relié à son étiquette visible « الكلية / Faculté ».
  ```diff
  - <select id="faculte">
  + <select id="faculte" aria-labelledby="lbl-faculte">
  ```
- 🟢 **RGAA 11.1** · WCAG 1.3.1 / 4.1.2 · _règle_ — Champ relié à son étiquette visible « نوافق على شروط التسجيل / J'accepte les conditions d'inscription ».
  ```diff
  - <input type="checkbox" id="accord">
  + <input type="checkbox" id="accord" aria-labelledby="lbl-accord">
  ```
- 🟢 **RGAA 7.1, 7.3** · WCAG 2.1.1 / 4.1.2 · _règle_ — &lt;div> cliquable « تأكيد التسجيل / Valider l'inscription » remplacé par un vrai &lt;button> : focus clavier, Entrée/Espace, annoncé « bouton ».
  ```diff
  - <div class="btn" onclick="envoyer()">
  + <button type="button" class="btn" onclick="envoyer()">
  ```
- 🟢 **RGAA 7.5** · WCAG 4.1.3 · _règle_ — Zone de message #resultat déclarée role="status" : la confirmation et les erreurs sont lues à voix haute.
  ```diff
  - <div id="resultat" class="resultat">
  + <div id="resultat" class="resultat" role="status" aria-live="polite">
  ```
- 🟡 **RGAA 1.1, 1.3** · WCAG 1.1.1 · _règle_ — Alternative proposée pour img/logo.svg : « Logo جامعة الأمل Université El Amal — site de démonstration »
  ```diff
  - <img src="img/logo.svg" class="logo">
  + <img src="img/logo.svg" class="logo" alt="Logo جامعة الأمل Université El Amal — site de démonstration">
  ```
- 🟡 **RGAA 1.1, 1.3** · WCAG 1.1.1 · _règle_ — Alternative proposée pour img/carte-cin.svg : « رقم بطاقة التعريف / N° CIN : exemple (carte cin) »
  ```diff
  - <img src="img/carte-cin.svg" class="cin-help">
  + <img src="img/carte-cin.svg" class="cin-help" alt="رقم بطاقة التعريف / N° CIN : exemple (carte cin)">
  ```

### 👤 Pour un humain

- [ ] img/logo.svg : « Logo جامعة الأمل Université El Amal — site de démonstration » — texte faible, à réécrire (source règle, relecture humaine requise).
- [ ] img/carte-cin.svg : « رقم بطاقة التعريف / N° CIN : exemple (carte cin) » — plausible (source règle, relecture humaine requise).
- [ ] axe `color-contrast` (1) : Elements must meet minimum color contrast ratio thresholds — non corrigé automatiquement (choix de design).

### 📸 Preuves

| Avant (fin du parcours) | Après (fin du parcours) |
|---|---|
| <img src="https://github.com/ai-forinclusion/enable/blob/a11y-agent/pr-1/.a11y-agent/evidence/before-task.png?raw=true" width="420"> | <img src="https://github.com/ai-forinclusion/enable/blob/a11y-agent/pr-1/.a11y-agent/evidence/after-task.png?raw=true" width="420"> |

📄 [Brouillon de déclaration RGAA](https://github.com/ai-forinclusion/enable/blob/a11y-agent/pr-1/.a11y-agent/evidence/declaration-rgaa.md) — critères mesurés pré-remplis, critères manuels marqués pour l'auditeur.

<sub>A11y Agent · agent de tâche (clavier + arbre d'accessibilité) → correcteur → vérificateur indépendant · axe-core · LLM désactivé (règles seules)</sub>