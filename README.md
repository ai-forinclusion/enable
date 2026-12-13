# Qally

[![CI](https://github.com/ai-forinclusion/enable/actions/workflows/ci.yml/badge.svg)](https://github.com/ai-forinclusion/enable/actions/workflows/ci.yml) [![A11y Agent](https://github.com/ai-forinclusion/enable/actions/workflows/a11y.yml/badge.svg)](https://github.com/ai-forinclusion/enable/actions/workflows/a11y.yml)

**Qally rend le web utilisable par les personnes handicapées, en français et en arabe.** Projet réalisé au hackathon
AI for Inclusion, Tunis, du 11 au 13 décembre 2026.

## Le problème

Un seul champ sans nom suffit pour qu'une personne aveugle ne puisse pas terminer une inscription en ligne. Les outils
habituels listent des erreurs ; ils ne disent pas si la personne peut finir ce qu'elle est venue faire.

## Deux produits

| | Agent Qally (B2B) | Regard (B2C) |
|---|---|---|
| **Pour qui** | Les équipes qui développent un site | La personne qui lit |
| **Ce que c'est** | Une GitHub Action | Une extension gratuite pour Chrome et Edge |
| **Ce qu'il fait** | Teste le site comme quatre personas, corrige le code, vérifie chaque correctif et ouvre une PR brouillon | Suivi du regard par webcam, lecture à voix haute, texte des images, aide à la dyslexie |
| **Code** | [`agent/`](agent/a11y_agent/) | [`regard/`](regard/) |

L'agent corrige les sites à la source. Regard aide sur toutes les autres pages. Les entreprises clientes de l'agent
obtiennent Regard Plus pour leurs équipes, depuis l'Espace client du [site](site/).

## La démo : s'inscrire à l'université

Un portail d'inscription fictif, en arabe et en français, avec des barrières placées exprès.

| Avant | Après l'agent | Copie entièrement corrigée |
|---|---|---|
| ![Page d'inscription avant l'agent](demos/club-site/resultats/avant.png) | ![La même page après les correctifs de l'agent](demos/club-site/resultats/apres-agent.png) | ![La page avec, en plus, les corrections faites à la main](demos/club-site/resultats/apres-corrige.png) |

La plupart des correctifs de l'agent s'entendent plus qu'ils ne se voient : nom des champs, langue et sens de la page,
message de confirmation annoncé. Après eux, la persona aveugle termine l'inscription, ce qu'elle ne pouvait pas faire avant.

Preuves : [rapport complet](demos/club-site/resultats/rapport.md) · [correctifs](demos/club-site/resultats/a11y-fix.patch)
· [ce qui a été corrigé à la main](demos/club-site-corrige/CORRECTIONS.md).

## Comment marche l'agent

![L'orchestrateur pilote sept sous-agents : percepteur, testeur, auditeur, localisateur, correcteurs, vérificateur et rapporteur](docs/architecture-slide.png)

1. **Tester.** Quatre personas (aveugle, clavier seul, malvoyante, attention / dyslexie) essaient la vraie tâche.
2. **Localiser.** Chaque barrière est reliée au fichier et à la ligne.
3. **Corriger.** Un correcteur par fichier, avec des garde-fous qui refusent de toucher à la logique.
4. **Vérifier.** Un vérificateur séparé reconstruit et reteste l'application.
5. **Prouver.** Une PR brouillon avec les mesures avant / après. Un humain décide de la fusionner.

Le code décide de chaque étape ; l'IA propose. L'agent marche aussi sans clé d'IA, avec des règles.

## Résultats mesurés

| Mesure | Résultat |
|---|---|
| Portail d'inscription, sans IA | 12 problèmes corrigés et vérifiés sur 36 détectés ; 24 laissés à un humain |
| Barrières placées dans 4 applications open source | 11 détectées sur 11 ; 4 corrigées avec IA, 2 par règles seules |

Petit échantillon, barrières choisies par nous : c'est un contrôle, pas une étude. [Méthode et détails](bench/results.md).

## Essayer

**Regard**, sans compte ni clé : dans `chrome://extensions`, activez le mode développeur, cliquez sur « Charger
l'extension non empaquetée » et choisissez le dossier `regard/extension`. Sur une page web, faites `Alt+Maj+R`.

**Le site** (Node 22) : les pages s'affichent sans configuration. L'Espace client et les formulaires demandent une base
Neon, voir [site/README.md](site/README.md).

```bash
cd site && npm install
npx netlify-cli dev --functions netlify/functions --internal-disable-edge-functions   # http://localhost:8888
```

**L'agent** (Python 3.11 ou plus, Node 22, macOS ou Linux ; pour Windows, voir [docs/LOCAL-DEMO.md](docs/LOCAL-DEMO.md)) :

```bash
make setup   # dépendances
make demo    # boucle complète sur l'application de démonstration
make test    # tests du plugin, du site et de l'agent
```

**Sur votre projet** : [docs/REFERENCE.md](docs/REFERENCE.md) explique comment ajouter l'action à un dépôt.

## Limites

- Qally ne déclare jamais un site en règle. Les tests automatiques ne couvrent qu'une partie des critères : un audit humain reste nécessaire.
- L'agent corrige le React (JSX), les templates Angular, le HTML et le CSS. Vue et Svelte ne sont pas pris en charge.
- Une webcam indique à Regard le paragraphe regardé, pas le mot exact.
- Le paiement en ligne n'est pas encore ouvert.

## Organisation du dépôt

| Chemin | Contenu |
|---|---|
| [`agent/`](agent/) | L'agent Python et ses tests |
| [`regard/`](regard/) | L'extension Regard (licence MIT) et sa première version web |
| [`site/`](site/) | Site vitrine, page Regard, Espace client et API |
| [`demo-app/`](demo-app/) | Application React de démonstration, avec des barrières volontaires |
| [`demos/`](demos/) | Portail d'inscription : version avant, version corrigée, résultats |
| [`bench/`](bench/) | Mesures sur 4 applications open source |
| [`docs/`](docs/) | [Architecture](docs/ARCHITECTURE.md), [référence de l'agent](docs/REFERENCE.md), [démo locale](docs/LOCAL-DEMO.md) |

Le développement a été assisté par IA (Claude Code) ; les consignes données aux assistants sont dans [CLAUDE.md](CLAUDE.md).
