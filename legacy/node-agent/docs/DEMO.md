# Démo live — A11y Agent (≈ 2 min dans le pitch de 5 min)

## Avant de monter sur scène (la veille)

1. Settings → Actions → General → Workflow permissions : cocher **Allow GitHub Actions to create and approve pull requests** (organisation **et** dépôt).
2. Settings → Secrets → Actions : `ANTHROPIC_API_KEY` (textes alternatifs AR/FR + agent autonome).
3. Préparer une branche de démo qui casse l'accessibilité, ex. `demo/live` (copie de `feature/telephone`), **sans** ouvrir la PR.
4. Ouvrir dans des onglets : le site de démo (`demo-site/index.html`), la page « Compare » de `demo/live`, et `report/index.html` d'une exécution locale (`npm run demo`) comme filet de sécurité.
5. Edge plutôt que Chrome pour « Écouter avant / après » (voix arabe Microsoft intégrée).

## Déroulé

| Temps | À l'écran | À dire |
|---|---|---|
| 0:00 | Le formulaire d'inscription | « Voici une inscription universitaire. Pour vous, elle marche. » |
| 0:15 | Rapport → **Écouter avant** | « Voici ce qu'entend Amira, étudiante aveugle : *zone de texte, zone de texte, zone de texte*… et le bouton Valider n'existe pas pour elle. » |
| 0:35 | Ouvrir la PR `demo/live` | « Un développeur pousse une modification. A11y Agent se lance tout seul. » |
| 0:40 | Check rouge + commentaire (~25 s) | « 0 étape sur 7. Il explique pourquoi, en français, pour chaque étape. » |
| 1:05 | PR de correctifs : le diff | « Des éditions minimes du code source : étiquettes reliées, vrai bouton, langue arabe déclarée, textes alternatifs en arabe et en français. » |
| 1:25 | Bloc vérificateur | « Un second agent, qui ne fait pas confiance au premier : il rejoue la tâche, 7 sur 7, aucune régression, 0,00 % de pixels changés pour les voyants. » |
| 1:40 | **Écouter après** | « Et voilà ce qu'Amira entend maintenant. » |
| 1:50 | Brouillon RGAA | « Et la déclaration d'accessibilité est pré-remplie : 11 critères mesurés, le reste marqué pour l'auditeur. » |

Plan B sans réseau : `npm run demo` puis ouvrir `report/index.html` (≈ 5 s, tout en local).

## Questions probables

- **« GitHub / BrowserStack font déjà des scans. »** Ils comptent des règles. Nous testons une **tâche réelle** (0/7 → 7/7), en **arabe et français/RTL**, avec un **vérificateur séparé** et une **déclaration RGAA** pré-remplie.
- **« Et si l'IA se trompe ? »** Le correcteur n'applique seul que des corrections déterministes. Ce qui demande du jugement (textes alternatifs) est proposé, vérifié et marqué « à relire ». Le vérificateur rejette toute régression ou tout changement visuel (test automatisé à l'appui).
- **« Ça marche sur un vrai site ? »** Oui pour tout HTML servi statiquement ; une tâche = un fichier JSON (ou un simple but en langage naturel en mode agent). Frameworks (React, Angular) : même agent, le correcteur pointe le fichier source — prochaine étape.
- **« 11 critères sur 106 ? »** C'est écrit noir sur blanc dans la déclaration. L'outil réduit le travail de l'auditeur, il ne le remplace pas.
