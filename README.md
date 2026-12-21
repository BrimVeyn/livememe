# LiveMeme

Envoie un mème depuis Discord, il s'affiche en même temps sur l'écran de tous ceux qui sont en vocal, avec ta tête et ton pseudo.

## Installer

Télécharge la dernière version sur la page [Releases](https://github.com/nbardavid/livememe/releases/latest) :

- **Mac (puce Apple, M1 et plus)** : `LiveMeme-…-mac-arm64.dmg`
- **Mac (Intel)** : `LiveMeme-…-mac-x64.dmg`
- **Windows** : `LiveMeme-…-windows-setup.exe`

L'app n'est pas signée par Apple ou Microsoft, donc au premier lancement :

- **Mac** : ouvre l'app une fois, puis Réglages Système → Confidentialité et sécurité → « Ouvrir quand même ».
- **Windows** : « Informations complémentaires » → « Exécuter quand même ».

L'app vit dans la barre des menus (Mac) ou près de l'horloge (Windows). Au premier lancement, la fenêtre de réglages s'ouvre avec un code : sur le serveur Discord, tape `/lier` et colle-le. C'est fait une fois pour toutes.

## Utiliser

| Commande | Effet |
|---|---|
| `/meme` | Affiche un fichier ou un lien (TikTok, YouTube, image, vidéo) chez tous ceux qui sont en vocal |
| `/stop` | Coupe le mème en cours chez tout le monde |
| `/clearqueue` | Coupe le mème en cours et vide la file |
| `/lier` | Relie ton app à ton compte Discord |

**Ctrl + Maj + X** coupe le mème en cours chez toi seulement. Écran, position, volume et son se règlent dans les réglages de l'app.

Tu ne reçois rien quand tu n'es pas dans un salon vocal du serveur.

## Développer

- `server/` : bot Discord + relais WebSocket + téléchargement des vidéos (yt-dlp). `npm start`, avec `DISCORD_TOKEN` et `SEND_KEY` dans `server/.env`.
- `app/` : l'app Electron. `npm start` ; `LIVEMEME_SERVER=ws://localhost:3210` pour viser un serveur local.
- `deploy/` : service systemd et `deploy.sh`, qui met en ligne ce qui est sur `main`.
- Nouvelle version de l'app : monter `version` dans `app/package.json`, puis `npm run release` dans `app/`. Windows se met à jour tout seul, Mac affiche un bouton de téléchargement.
