# Université Horizon : qui a corrigé quoi

Version de départ : `demos/club-site/site` (non modifiée).
Version finale : `demos/club-site-corrige/site` = départ + patch de l'agent + revue de l'équipe.

## 1. Corrigé par l'agent (règles, vérifié par re-parcours)

Source : `demos/club-site/resultats/rapport.md` et `a11y-fix.patch`. Aucun correctif IA dans ce run (pas de clé IA active).

| Barrière | WCAG | Correction |
|---|---|---|
| Page arabe sans langue ni direction | 3.1.1 | `lang="ar" dir="rtl"` |
| 4 champs sans nom (nom, e-mail, AR + FR) | 1.3.1, 4.1.2 | vrais `<label for>` |
| Confirmation d'inscription non annoncée (AR + FR) | 4.1.3 | message rendu annonçable (`role="status"`) |
| 3 textes et boutons trop pâles (bandeau, « Archive », textes gris) | 1.4.3 | couleurs à 4,5:1 minimum |

## 2. Détecté par l'agent, laissé « à traiter par un humain », corrigé par l'équipe

| Barrière | WCAG | Pourquoi l'agent n'a pas tranché | Correction de l'équipe |
|---|---|---|---|
| Bouton « Valider / تأكيد التسجيل » trop pâle | 1.4.3 | couleur non traçable à une règle CSS sûre | fond #0b4f6c, texte blanc |
| Boutons A- / A / A+ trop pâles | 1.4.3 | idem | texte foncé, bordure visible |
| Bannière sans texte alternatif | 1.1.1 | image ambiguë (10 correspondances) | alt décrivant le message |
| Boutons « Partager » et « Imprimer » sans nom (icônes seules) | 4.1.2 | bouton ambigu (4 boutons de même classe) | `aria-label` « Partager » / « Imprimer » |
| Bouton recherche et lien RSS sans nom | 4.1.2 | pas de `data-src` pour l'élément | `aria-label="بحث"`, texte « تدفّق RSS » |
| Interlignage et espacement serrés | 1.4.8 | réglage de page, pas une ligne précise | interligne 1,6, espacement normal |

## 3. Ajouté par l'équipe, non détecté automatiquement

- Bordures des champs presque invisibles (contraste non textuel, WCAG 1.4.11) : bordure #9fb6c1. Aucun test automatique ne l'a signalé.
- Menu « القراءة / Lecture » : préférences d'affichage personnelles. Ce n'est pas une correction d'accessibilité.
- Texte un peu plus grand (17 px).

## Mesure finale (scan axe-core sur la version finale)

- Page arabe : 0 élément en violation · page française : 0 élément en violation.
- Ce scan automatique ne couvre pas tout : un test avec un lecteur d'écran (NVDA ou Narrateur) reste nécessaire.
