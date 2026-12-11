# ♿ A11y Agent

> « Aujourd'hui, une étudiante aveugle ne peut pas s'inscrire à l'université en ligne. Après un commit, elle peut — et on le prouve. »

A11y Agent teste chaque pull request **comme le ferait une personne aveugle ou qui navigue au clavier**, corrige ce qui peut l'être sans risque, fait vérifier les corrections par un **second agent indépendant**, puis ouvre une PR avec les preuves avant/après. Pensé pour l'**arabe et le français**, pages RTL comprises.

AI for Inclusion Hackathon, Tunis, décembre 2026 — pistes T1 (accessibilité numérique) et T4 (barrières numériques).

## Comment ça marche

```
PR ouverte ──► 1. Agent de tâche ──► 2. Correcteur ──► 3. Vérificateur indépendant ──► 4. Preuves
               clavier seul +       éditions minimes     rejoue la tâche, compare      commentaire PR, PR de
               arbre d'accessibilité  du code source      axe, diff pixel, relit l'IA   correctifs, brouillon RGAA
```

1. **Agent de tâche** (`src/audit.mjs`) — ouvre le site dans Chromium et réalise une vraie tâche (`tasks/*.json`) en n'utilisant que ce qu'un lecteur d'écran expose (rôle + nom accessible) et les touches Tab / Entrée / Espace. Il enregistre ce que NVDA annoncerait à chaque Tab, lance axe-core et des contrôles propres à l'arabe et au français (`lang`, `dir="rtl"`, passages en français).
2. **Correcteur** (`src/fix.mjs`) — modifie le **code source** par éditions chirurgicales (pas de reformatage) : langue et sens de lecture, champs reliés à leur étiquette visible, `<div>` cliquable → `<button>`, messages de statut `role="status"`, passages `lang="fr"`. Les textes alternatifs d'images sont rédigés en arabe et en français par un LLM (Claude, vision) et toujours marqués « à relire ».
3. **Vérificateur** (`src/verify.mjs`) — ne fait pas confiance au correcteur : il rejoue la tâche, refuse toute régression axe, compare le rendu pixel par pixel (les voyants ne doivent rien voir changer) et juge les textes IA.
4. **Preuves** (`src/report.mjs`, `src/rgaa.mjs`) — commentaire de PR, rapport HTML (avec « Écouter avant / après »), et **brouillon de déclaration d'accessibilité RGAA 4.1** : critères mesurés pré-remplis, critères manuels marqués pour un auditeur humain.

## Lancer en local

```bash
npm install
npx playwright install chromium     # ou CHROME_PATH=/chemin/vers/chrome
npm run demo                        # rapport dans report/index.html
export ANTHROPIC_API_KEY=...        # optionnel : textes alternatifs AR/FR par Claude
```

Sur le site de démo (`demo-site/`, une inscription universitaire fictive) : **0/7 étapes avant → 7/7 après**, 0,00 % de pixels modifiés.

## Sur GitHub

`.github/workflows/a11y-agent.yml` s'exécute à chaque PR : commentaire avec preuves, PR de correctifs vers la branche de la PR, et check rouge tant que la tâche est bloquée. Configuration : `a11y-agent.config.json` (site + tâche). Secret optionnel : `ANTHROPIC_API_KEY`.

## Ce que l'outil ne prétend pas

Il ne remplace pas un audit : il mesure 11 critères RGAA sur 106 et l'écrit. Les choix de design (contrastes) et la pertinence des textes restent à un humain.
