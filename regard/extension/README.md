# Regard — extension de navigateur

Regard sur **n'importe quelle page web** : un clic sur l'icône ajoute le panneau Regard par-dessus la page et lit le texte de la page elle-même.
Chrome, Edge, Brave (Manifest V3, Chrome 116 ou plus récent).

## Installer (sans boutique)

1. Ouvrez `chrome://extensions` (ou `edge://extensions`).
2. Activez le **mode développeur**.
3. **Charger l'extension non empaquetée** → choisissez ce dossier `extension/`.
4. Épinglez l'icône Regard dans la barre d'outils.

Pour la partager : zippez le dossier `extension/` ; les autres le chargent de la même façon.

## Utiliser

- **Icône Regard** ou **Alt+Maj+R** : ouvre ou ferme Regard sur la page.
- **Lecture** : `Alt+L` lit le paragraphe courant à voix haute, mot par mot ; `Échap` arrête.
- **Navigation** : `Alt+↓` / `Alt+↑` paragraphe suivant / précédent, `Alt+T` titre suivant (`Maj` : précédent).
- **Image vers texte (OCR)** : clic droit sur une image → « Lire cette image avec Regard », ou « Choisir une image », ou `Ctrl+V`. Les blocs reconnus sont cliquables sur l'image et se lisent comme la page.
- **Scanner dyslexie** : chaque page reçoit un score sur 100 ; sous 70, OpenDyslexic et des espacements larges s'activent (avec « Désactiver »).
- **Réinitialiser** (`Alt+R`) : tous les réglages par défaut en un geste, avec « Annuler ». La calibration de la caméra est conservée.
- **Caméra** : la première fois, Regard ouvre une page pour autoriser la webcam **une seule fois** pour l'extension ; ensuite elle marche sur tous les sites. Vérification, calibration (≈ 1 min), puis le paragraphe regardé s'éclaire ; un clignement long (½ s) lance ou arrête la lecture. La calibration est reprise sur les pages suivantes tant que la taille de la fenêtre ne change pas.
- Sans caméra : bouton **Souris** (la souris joue le rôle du regard) ou le clavier.

## Comment c'est construit

| Fichier | Rôle |
|---|---|
| `manifest.json` | Permissions : `activeTab`, `scripting`, `storage`, `contextMenus`, `offscreen`. Aucun accès permanent aux sites. |
| `background.js` | Ouvre Regard sur l'onglet cliqué, menu clic droit, capture d'écran pour l'OCR, document hors écran. |
| `content.js` | Le panneau (Shadow DOM : les styles du site ne le touchent pas), les paragraphes de la page, le focus dessiné par-dessus, la lecture, la navigation, le scanner, la calibration, la réinitialisation. |
| `panel.css` | Charte Qally v2 (violet `#5B34E0`, pilules, cibles 44 px, focus 3 px, clair/sombre selon le système). |
| `page.css` | Seuls styles ajoutés à la page : surlignage des mots, police OpenDyslexic. |
| `offscreen.html/.js` | Webcam + MediaPipe Face Landmarker (une seule fois pour tout le navigateur) et Tesseract.js. |
| `permission.html/.js` | Autorisation de la caméra, une seule fois. |
| `lib/`, `fonts/` | Tout est inclus (≈ 34 Mo) : une extension ne peut pas charger de code depuis Internet. |

Le texte de la page n'est jamais modifié : le focus est un cadre dessiné au-dessus, les mots lus sont surlignés avec la CSS Custom Highlight API.

## Abonnements

| Offre | Prix | Jetons par jour | Par exemple |
|---|---|---|---|
| Gratuit | 0 DT | 50 | 30 min de suivi du regard + 4 images |
| Regard Plus | 19 DT / mois | 1000 | 8 h de suivi du regard + 100 images |

- Lire une image (OCR) : 5 jetons, seulement si du texte est trouvé. Suivi du regard : 1 jeton par minute de lecture (préréglage et calibration gratuits, onglet caché non compté).
- Toujours gratuit : lecture à voix haute, navigation, taille du texte, OpenDyslexic, espacements, scanner dyslexie, réinitialiser, mode souris.
- Les jetons reviennent à minuit (heure de l'ordinateur). Réglages : `quota.js` (`COST`, `PLANS`).
- Regard Plus s'active avec un code signé (ECDSA P-256) sur la page des offres (`plans.html`, bouton « Passer à Plus » du panneau).
  Créer un code : `node tools/license.mjs sign +30` (la clé privée est dans `~/.regard/license-private.jwk`, hors du dépôt, à ne jamais publier).
- Le paiement en ligne n'est pas branché : mettre l'adresse de paiement du prestataire (Konnect, Flouci…) dans `CHECKOUT_URL` (`quota.js`). Le serveur de paiement devra signer le code après chaque mois payé.
- Le compteur est dans le navigateur : une personne technique peut le contourner. Pour un vrai contrôle, il faut un serveur de comptes.

## Vie privée

Les images de la caméra et les images lues sont analysées **sur cet ordinateur** et ne sont jamais envoyées. Regard ne s'exécute que sur l'onglet où vous l'ouvrez.

## Limites connues

- Pages interdites aux extensions : `chrome://`, boutique d'extensions, lecteur PDF intégré.
- Applications qui dessinent leur texte dans un canvas (Google Docs, Figma) : pas de texte à lire, seul l'OCR fonctionne.
- Le menu clic droit et le raccourci donnent l'accès à l'onglet ; sans eux (page rechargée), recliquez sur l'icône.
- Une webcam sait quel **paragraphe** vous regardez, pas quel mot.

## Licences des composants inclus

MediaPipe Tasks Vision et le modèle Face Landmarker (Apache-2.0), Tesseract.js et les données `fra`/`ara` (Apache-2.0),
OpenDyslexic, Poppins, Inter, IBM Plex Sans Arabic (SIL Open Font License).
