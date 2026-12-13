# 👁 Regard — lecteur à suivi du regard · قارئ بتتبّع النظر

Regard suit vos yeux avec une simple webcam : le paragraphe que vous lisez s'éclaire, le reste s'efface. Fermez les yeux une demi-seconde et il vous est lu à voix haute, en français ou en arabe, mot par mot.

Pensé pour les personnes qui se perdent dans un long texte (troubles de l'attention, dyslexie, basse vision) et pour la lecture mains libres. Projet du hackathon **AI for Inclusion**, Tunis, décembre 2026.

## Fonctionnalités

- **Concentration** : le paragraphe regardé reste net, le reste s'estompe (projecteur, flou ou cadre), ou une bande de lecture suit vos yeux.
- **Lecture mains libres** : un clignement long (yeux fermés ½ s) lance ou arrête la lecture à voix haute, avec le mot prononcé surligné en direct.
- **Carte de lecture** : montre les paragraphes vraiment lus et ceux qui ont été sautés.
- **Écriture guidée** : le paragraphe où se trouve le curseur s'éclaire en bleu.
- **Vérification avant calibration** : la caméra en direct avec les repères des yeux et des iris, et une checklist (lumière, contre-jour, distance, centrage, taille de l'iris, stabilité, vitesse) qui dit quoi corriger.
- **Calibration notée** : points fixes, poursuite d'un point mobile, phase « tête qui bouge », puis 5 points de vérification qui mesurent la précision réelle.
- **Confort** : thèmes clair / sépia / sombre, espacements adaptés à la dyslexie, taille du texte, réglages de sensibilité et de stabilité.
- Ouvrir et enregistrer des fichiers `.txt`, textes arabes affichés de droite à gauche.

## Lancer

Il faut [Node.js](https://nodejs.org/) (aucune dépendance à installer).

```bash
npm start
```

Puis ouvrez **http://localhost:5173** dans Chrome ou Edge. Les navigateurs n'autorisent la caméra que sur `localhost` ou `https://`, pas en ouvrant le fichier par double-clic.

Sans caméra : bouton « Souris » (la souris joue le rôle du regard), ou **http://localhost:5173/?fake** pour une démonstration complète avec un visage simulé.

## Pour un bon suivi

1. **Lumière de face**, rien de lumineux derrière vous (pas de fenêtre dans le dos).
2. Caméra **à hauteur des yeux**, objectif propre, à **50–70 cm** de l'écran.
3. Pendant la calibration (environ 1 min), suivez chaque point des yeux sans bouger la tête, et gardez l'onglet au premier plan.
4. Après la calibration, ne changez plus de position ; sinon « Recalibrer ».
5. Si le surlignage bouge trop peu, augmentez la **sensibilité** ; s'il sautille, augmentez la **stabilité**.

Une webcam sait quel **paragraphe** vous regardez, pas quel mot : pour une précision au mot près, il faut un eye-tracker dédié.

## Comment ça marche

- [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) (Apache-2.0) détecte 478 repères du visage, les iris, la pose de la tête et des « blendshapes » de direction du regard.
- Une régression ridge, réglée par validation croisée sur les points de calibration, transforme ces mesures en position à l'écran ; une correction de gain compense le tassement vers le centre.
- Un filtre de fixation et un filtre One Euro stabilisent le résultat ; chaque clic en regardant l'endroit cliqué affine le modèle.

## Vie privée

Les images de la caméra sont analysées **dans le navigateur** et ne sont jamais envoyées. Seuls le moteur et le modèle MediaPipe sont téléchargés au premier lancement (jsDelivr et Google Storage).

## Licence

MIT
