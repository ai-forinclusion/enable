# Qally · A11y Agent : architecture et technologies

Qally est une GitHub Action. À chaque pull request, elle teste l'application web comme le feraient des personnes
handicapées, corrige les barrières d'accessibilité sans risque, vérifie chaque correctif séparément, puis ouvre une
**PR brouillon** avec les preuves. Elle gère le français et l'arabe, pages de droite à gauche comprises.

Le projet comprend aussi **Regard**, une extension de navigateur pour la personne qui lit (voir [plus bas](#regard)).

*État du code au 13 décembre 2026.*

## Les fonctionnalités en un schéma

![Les cinq étapes de l'agent : tester, localiser, corriger, vérifier, prouver, avec les fonctions transverses et les services autour](features.svg)

Trois principes expliquent l'architecture :

- **Le code décide, l'IA propose.** L'enchaînement des étapes, les garde-fous et les critères de réussite sont du code.
- **Le correcteur ne se note pas lui-même.** Un vérificateur séparé reconstruit et reteste l'application.
- **Seuls des chiffres mesurés sont publiés.** Ce qui n'a pas été testé est signalé comme tel.

## Architecture complète

![À gauche, le site en trois tiers. À droite, l'orchestrateur, ses sept sous-agents, la passerelle IA et la mémoire partagée](architecture-complete.svg)

Le projet réunit deux systèmes indépendants. Le **site** suit une architecture 3-tiers : navigateur, fonctions Netlify,
base Neon. La **composante IA** s'exécute dans la CI du client. Deux liens les relient : la clé de licence, que le client
copie dans ses secrets GitHub, et l'envoi facultatif des chiffres d'un run.

### Qui communique avec qui

| De | Vers | Moyen | Contenu |
|---|---|---|---|
| Navigateur | Fonctions Netlify | HTTPS, JSON | Demande de clé, devis, lecture des statistiques |
| Fonctions Netlify | Neon | SQL paramétré par HTTP | Essais, devis, chiffres des runs |
| Orchestrateur | Sous-agents | Appel de fonction Python | Scan, constats, correctifs ; l'état reste dans `Run.ctx` |
| Sous-agents | Orchestrateur | Valeur de retour | Objets pydantic ou dictionnaires, copiés dans `reports/` |
| Vérificateur | Percepteur et testeur | Appel direct | Nouveau scan et nouveaux parcours sur `:4174` |
| Vérificateur | Correcteurs | `reports/run_state.json` | Diff précédent et erreur exacte, pour le second essai |
| Correcteurs | Garde-fous | Appel Python, puis Node pour le JSX | Code avant et après |
| Sous-agents | Fournisseur d'IA | `llm.ask_json`, HTTPS | Consigne et contenu ; réponse en JSON validé |
| Orchestrateur | Workflow GitHub | Fichiers de `reports/` | Patch et corps de la PR brouillon |
| Orchestrateur | `POST /api/stats` | HTTPS, clé en Bearer | Chiffres seulement, si activé et avec un plan payant |

Les sous-agents ne se parlent pas par messages libres. L'orchestrateur transmet les résultats de l'un à l'autre ; les
deux exceptions, toutes deux codées, sont les lignes du vérificateur ci-dessus.

## Vue d'ensemble

```mermaid
flowchart TB
  subgraph GH["GitHub du client"]
    PR["Pull request"]
    DRAFT["PR brouillon<br/>a11y-fix/pr-N"]
  end
  subgraph CI["GitHub Actions"]
    APP["App construite<br/>et servie sur :4173"]
    AGENT["Agent Python<br/>a11y_agent"]
    CHROME["Chromium<br/>Playwright + axe-core"]
    WT["Worktree git<br/>servi sur :4174"]
  end
  LLM["Fournisseur d'IA (optionnel)<br/>Claude, Groq ou Gemini"]
  subgraph WEB["Site Qally sur Netlify"]
    PAGES["index.html<br/>regard.html<br/>client.html"]
    FN["Fonctions<br/>trial, quote, stats, regard"]
    DB[("Neon PostgreSQL")]
  end
  PR --> APP
  AGENT -->|pilote| CHROME
  CHROME -->|teste| APP
  CHROME -->|reteste| WT
  AGENT -->|applique les correctifs| WT
  AGENT <-->|JSON strict| LLM
  AGENT -->|patch vérifié + rapport| DRAFT
  AGENT -.->|chiffres seulement, si activé| FN
  PAGES --> FN
  FN --> DB
```

Le code source ne va jamais sur le site Qally. Si une clé d'IA est configurée, des extraits (fichier à corriger,
diffs, captures d'écran) sont envoyés au fournisseur choisi.

## Le pipeline

```mermaid
flowchart LR
  BUILD --> PERCEIVE --> WALK --> AUDIT --> LOCATE --> FIX --> VERIFY --> RETRY
  RETRY -->|correctif refusé, une fois| FIX
  RETRY --> REPORT
  LOCATE -->|plan gratuit| REPORT
  BUILD -->|erreur| FAILED
```

| Étape | Ce qu'elle fait | Module | IA |
|---|---|---|---|
| BUILD | Construit l'app avec `data-src="fichier:ligne"` et la sert | `orchestrator.py` | Non |
| PERCEIVE | axe-core, arbre ARIA, langue et direction, parcours Tab, confort de lecture, capture | `perceiver.py` | Non |
| WALK | 4 personas tentent la vraie tâche au clavier, 25 étapes au plus | `walker.py` | Optionnelle |
| AUDIT | Qualité des textes alternatifs, focus visible, ordre du focus en RTL ; conseils de simplification | `auditor.py`, `simplifier.py` | Oui |
| LOCATE | Retrouve le fichier et la ligne, puis classe : bloquant, gênant, mineur | `locator.py`, `triage.py` | Tri seulement |
| FIX | Un correcteur par fichier, en parallèle, puis contrôle des garde-fous | `fixer.py`, `guardrails.py` | Optionnelle |
| VERIFY | Worktree isolé, build, rescan, nouveaux parcours, mise en page à ± 4 px, critique | `verifier.py` | Critique seulement |
| RETRY | Renvoie l'erreur exacte au correcteur ; ajoute les barrières découvertes après les premiers correctifs | `memory.py` | Non |
| REPORT | Corps de PR, aperçu vocal, récit d'Amira, projet de déclaration | `reporter.py`, `narrator.py`, `statement.py` | Récit seulement |

Le moteur par défaut est LangGraph. `A11Y_ENGINE=native` utilise une simple boucle Python, avec les mêmes fonctions.

### Les quatre personas

| Persona | Comment elle utilise la page |
|---|---|
| Aveugle | Uniquement les rôles et noms accessibles, comme un lecteur d'écran |
| Clavier seul | Voit la page, sans souris |
| Malvoyante | Zoom 200 %, écran de 320 px |
| Attention / dyslexie | Clavier, animations réduites demandées au système |

La réussite est décidée par le code (le texte de confirmation apparaît), jamais par le modèle.

### Quand un correctif est-il gardé ?

Toutes ces conditions doivent être remplies :

1. Les garde-fous l'acceptent : pas d'élément ajouté ou retiré, texte visible, imports et logique inchangés.
   Seule exception sur les gestionnaires d'événements : Échap peut appeler la fonction de fermeture existante.
2. Le build passe.
3. La violation a disparu et aucune nouvelle n'apparaît.
4. La mise en page ne bouge pas de plus de 4 px, avec des tolérances prévues pour un élément renommé ou un interligne corrigé.
5. Le critique IA ne le refuse pas. S'il est indisponible, un correctif par règles peut passer, un correctif écrit par l'IA non.

Après deux échecs, ou deux fois la même erreur, le problème est confié à un humain.

## L'IA

L'agent fonctionne sans clé, avec des règles. Les textes alternatifs et les noms d'icônes vont alors à un humain.

| Fournisseur, par ordre de priorité | Modèle par défaut | Usage |
|---|---|---|
| Anthropic | `claude-sonnet-5-5` | Correcteur, critique, auditeur |
| Anthropic | `claude-haiku-5-5` | Parcours, simplification, tri, récit |
| Groq | `qwen/qwen3.8-27b` | Toutes les tâches IA, sauf les parcours par défaut |
| Gemini | `gemini-3.6-flash` | Toutes les tâches IA, sauf les parcours par défaut |

- **Parcours** : pilotés par l'IA avec Claude ; sinon les étapes écrites dans `a11y.config.json` sont rejouées.
- **Réponses** : JSON strict validé par pydantic, un seul nouvel essai si la réponse est invalide.
- **Coût** : plafond de 0,40 $ par run pour Claude (`A11Y_MAX_USD`), puis règles seules.
- **Démo hors ligne** : `A11Y_LLM_CACHE=replay` rejoue les réponses de `.a11y/llm-cache/`.

## Technologies

| Domaine | Technologies |
|---|---|
| Agent | Python 3.11, asyncio, pydantic 2, LangGraph, SDK Anthropic |
| Navigateur et tests d'accessibilité | Playwright (Chromium), axe-core 4 |
| Analyse du code | Babel 8 (AST JSX/TSX), `html.parser` de Python, plugin Babel maison `data-src` |
| App de démonstration | React 19, React Router 7, TypeScript 7, Vite 8, oxlint |
| Site | HTML, CSS et JavaScript sans framework, fonctions Netlify en TypeScript |
| Base de données | Neon PostgreSQL (`@neondatabase/serverless`) ; PGlite pour les tests |
| Licences | Signatures Ed25519 : PyNaCl côté agent, TweetNaCl côté site ; ECDSA P-256 pour Regard Plus |
| Regard | Extension Manifest V3 sans étape de build, MediaPipe Face Landmarker, Tesseract.js, synthèse vocale du navigateur |
| CI | GitHub Actions, action composite, Node 22, `gh` |
| Qualité | pytest, `node --test`, ruff, mypy |

**Applications prises en charge** : Vite + React, Next.js, Angular (templates HTML) et HTML simple.
Vue et Svelte ne le sont pas. Détails dans [OTHER-PROJECT.md](OTHER-PROJECT.md).

## Site, licences et statistiques

| Route | Rôle | Table |
|---|---|---|
| `POST /api/trial` | Clé Team de 14 jours, une par organisation | `trials` |
| `POST /api/quote` | Demande de devis | `quotes` |
| `POST /api/stats` | Reçoit les chiffres d'un run, jamais de code | `runs` |
| `GET /api/stats` | Totaux et 50 derniers runs, pour `client.html` | `runs` |
| `POST /api/regard` | Échange une clé de licence contre un code Regard Plus, 30 jours au plus | Aucune |

| Plan | Pages | Contenu |
|---|---|---|
| Free | 2 | Parcours, scan et rapport, sans correctif |
| Team | 20 | + correctifs vérifiés, auditeur visuel, projet de déclaration |
| Enterprise | Sans limite | Mêmes fonctions que Team |

L'agent vérifie la clé hors ligne. Une clé absente, invalide, expirée ou prévue pour un autre dépôt donne le plan Free.

## Regard

Regard s'ajoute à la page ouverte, sans modifier son texte. Il tourne entièrement dans le navigateur :

| Partie | Rôle |
|---|---|
| `content.js` | Panneau, cadre de lecture, lecture à voix haute, navigation, score de lecture |
| `offscreen.js` | Webcam et reconnaissance du texte des images |
| `background.js`, `quota.js` | Ouverture sur l'onglet, compteur de jetons, vérification des codes Regard Plus |

Les images de la caméra ne quittent pas l'ordinateur. L'offre gratuite ne demande ni compte ni clé. Le compteur de jetons
est local : une personne technique peut le contourner, et un code Regard Plus peut être partagé avant son expiration.

## Sécurité

- En PR, le code de l'agent vient de la branche de base ou de l'action, jamais de la PR testée.
- Les secrets ne sont pas donnés à l'étape d'installation, qui exécute des scripts contrôlés par la PR.
- L'agent ne peut proposer des changements que dans `src_dir`.
- Chaque agent a un budget de temps, de jetons et d'essais.
- Les requêtes SQL du site sont paramétrées.
- Seul `site/public/` est servi : la configuration et le code des fonctions ne sont pas accessibles.

## Organisation du dépôt

| Chemin | Contenu |
|---|---|
| `agent/a11y_agent/` | L'agent Python |
| `agent/tests/` | Ses tests, avec une fausse API d'IA |
| `babel-plugin-data-src/` | Ajoute `data-src` aux éléments JSX, en scan seulement |
| `demo-app/` | `/inscription` (français) et `/facture` (arabe), avec des barrières volontaires |
| `site/` | Site vitrine, espace client, API et schéma SQL |
| `action.yml` | L'action réutilisable par les clients |
| `.github/workflows/` | Agent sur PR, CI, test de l'action, scan d'URL publiques |
| `a11y.config.json` | Pages, tâches et personas |
| `.a11y/` | Mémoire du dépôt, licence de démo, réponses d'IA enregistrées |
| `bench/` | Mesures sur 4 applications open source |
| `demos/` | Portail d'inscription fictif, avant et après, avec les rapports |
| `regard/` | L'extension Regard |
| `reports/` | Résultats générés, non versionnés |

## Lancer le projet

```bash
make setup   # dépendances Node et Python
make scan    # scan seul
make fix     # propose des diffs, sans modifier les fichiers
make demo    # boucle complète et tableau des personas
make test    # tests du plugin, du site et de l'agent
```

Voir aussi : [la référence de l'agent](REFERENCE.md), [le graphe du pipeline](graph.md) et [les mesures](../bench/results.md).
