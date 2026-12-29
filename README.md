# <img src="https://i.imgur.com/R9kh7bC.png" width="30"/> Wawacity Stremio Addon (fork de sfranzz)

Addon Stremio qui cherche sur Wawacity, convertit en liens directs via AllDebrid et permet la lecture des fichiers. Toutes les qualités, langues et tailles disponibles sont retournées comme sources Stremio distinctes. Un catalogue de livres audio (Wawacity et, en option, Bookys) est également disponible.

> ℹ️ Ce dépôt est un **fork personnel** du projet de [spel987](https://github.com/spel987/Wawacity-Stremio-Addon) (via [Percroy2](https://github.com/Percroy2/Wawacity-Stremio-Addon)). Le projet d'origine est archivé : pour suivre ses évolutions, voir [Dydhzo/wastream](https://github.com/Dydhzo/wastream).

<img src="https://i.imgur.com/oDxBfB1.jpeg">

## 🗒️ Prérequis

- Une clé API AllDebrid (⚠️ nécessité d'un compte **payant**) : https://alldebrid.com/apikeys
- Un jeton d'accès API TMDB (**compte obligatoire**) : https://www.themoviedb.org/settings/api

## 🚀 Installation et lancement

### Option 1 : Docker (recommandé)

L'image est construite et publiée automatiquement sur GitHub Container Registry (voir la section « Build et déploiement »).

#### Étape 1 : créer un fichier `docker-compose.yml`

```yaml
services:
  wawacity-addon:
    image: ghcr.io/sfranzz/wawacity-stremio-addon:latest
    container_name: wawacity-stremio-addon
    ports:
      - "7000:7000"
    volumes:
      - ./data:/app/data
    environment:
      - WAWACITY_URL=https://wawacity.wine
      - PORT=7000
      - DATABASE_TYPE=sqlite
      - DATABASE_PATH=/app/data/wawacity-addon.db
    restart: unless-stopped
```

#### Étape 2 : démarrer le conteneur

```bash
docker-compose up -d
```

#### Étape 3 : vérifier les logs

```bash
docker-compose logs -f
```

#### Étape 4 : configuration

- Accédez à `http://localhost:7000` dans votre navigateur (redirection vers `/configure`).
- Renseignez votre clé API AllDebrid et votre jeton d'accès API TMDB.
- Si Wawacity change d'adresse, modifiez l'URL dans la page de configuration ou la variable `WAWACITY_URL`. En cas de blocage par le FAI, [changez vos paramètres DNS](https://one.one.one.one/fr-FR/dns/).

Des exemples de stacks plus complètes (FlareSolverr, MediaFlow Proxy) sont disponibles dans le dossier [`deploy/`](deploy/).

### Option 2 : installation manuelle

```bash
git clone https://github.com/sfranzz/Wawacity-Stremio-Addon.git
cd Wawacity-Stremio-Addon
pip install -r requirements.txt
python -m wawacity.main
```

- Python 3.12 recommandé (version utilisée par l'image Docker).
- Le paquet système `unrar-free` est nécessaire pour l'extraction des archives de livres audio (installé automatiquement dans l'image Docker).
- Copiez `.env.example` vers `.env` pour personnaliser l'URL Wawacity, le port, etc.
- Accédez ensuite à `http://localhost:7000` pour la configuration.

<img src="https://i.imgur.com/54qqqVA.png">

## 🔒 Accès HTTPS depuis Stremio

Stremio n'accepte les addons distants qu'en **HTTPS** (seul `localhost` peut rester en HTTP). Si l'addon tourne sur un serveur ou un NAS, il faut donc l'exposer en HTTPS.

Exemple avec **Tailscale** (accès privé, certificat valide et renouvelé automatiquement) :

1. Dans la console d'administration Tailscale, activez **MagicDNS** et **HTTPS Certificates**.
2. Publiez l'addon (ici accessible en local sur le port `7000`) :

   ```bash
   tailscale serve --bg --https=8443 http://127.0.0.1:7000
   tailscale serve status
   ```

3. Ouvrez `https://<nom-machine>.<tailnet>.ts.net:8443/configure`, remplissez la configuration et utilisez le bouton d'installation dans Stremio.

Remarques :
- Tailscale n'accepte que les ports 443, 8443 et 10000 pour `serve`.
- Chaque appareil qui utilise l'addon doit être connecté à votre tailnet.
- Si l'addon tourne dans un autre conteneur que Tailscale, remplacez `127.0.0.1` par l'adresse IP de la machine hôte.
- Un reverse proxy classique (Nginx Proxy Manager, Traefik…) avec un certificat valide fonctionne aussi. Attention : un certificat expiré est refusé par Stremio (erreur « Failed to fetch »).

## ⚙️ Configuration

La configuration utilisateur (clés AllDebrid et TMDB, URL Wawacity, options Bookys et MediaFlow) se fait via la page `/configure` et est encodée dans le lien d'installation. Les variables d'environnement ci-dessous définissent les valeurs par défaut du serveur. Toutes sont optionnelles ; la liste commentée se trouve dans [`.env.example`](.env.example).

| Variable | Rôle | Défaut |
|---|---|---|
| `ADDON_ID`, `ADDON_NAME` | Identifiant et nom affichés de l'addon | `wawacity.ad`, `Wawacity AD` |
| `PORT` | Port d'écoute du serveur | `7000` |
| `WAWACITY_URL` | URL Wawacity par défaut (si non définie dans `/configure`) | `https://wawacity.wine` |
| `BOOKYS_URL` | Miroir Bookys pour les livres audio | `https://www6.bookys-ebooks.com` |
| `BOOKYS_EBOOK_AUDIO_CAT_ID` | ID de catégorie Bookys « Ebook audio » | `75` |
| `DATABASE_TYPE` | `sqlite` ou `postgresql` | `sqlite` |
| `DATABASE_PATH` | Fichier SQLite | `/app/data/wawacity-addon.db` |
| `DATABASE_URL` | Connexion PostgreSQL (requis si `postgresql`) | |
| `CONTENT_CACHE_TTL` | Cache des résultats films/séries (s) | `3600` |
| `DEAD_LINK_TTL` | Durée de marquage des liens morts (s) | `604800` |
| `SCRAPE_LOCK_TTL`, `SCRAPE_WAIT_TIMEOUT` | Verrous de recherche (s) | `300`, `30` |
| `ALLDEBRID_MAX_RETRIES`, `RETRY_DELAY_SECONDS` | Tentatives et délai AllDebrid | `10`, `2` |
| `CUSTOM_HTML` | HTML affiché sur la page de configuration | |
| `ADDON_PASSWORD` | Réserve l'addon aux personnes qui ont le mot de passe (plusieurs mots de passe séparés par des virgules). Voir ci-dessous | |
| `PROXY_URL` | Proxy HTTP/SOCKS sortant pour le scraper Wawacity | |
| `HOSTER_FAILURE_TTL` | Durée (secondes) pendant laquelle un hébergeur refusé par AllDebrid est placé en fin de liste | `86400` |
| `ENABLE_DEBUG_ROUTES` | Active les routes `/debug/*` (sinon elles répondent 404) | `false` |
| `UVICORN_RELOAD` | Rechargement automatique du serveur (développement uniquement) | `false` |
| `FLARESOLVERR_URL` | URL de FlareSolverr (Bookys uniquement) | |
| `MEDIAFLOW_URL`, `MEDIAFLOW_INTERNAL_URL`, `MEDIAFLOW_PASSWORD` | MediaFlow Proxy (aussi configurable par utilisateur dans `/configure`) | |

> ⚠️ **Adresse de Wawacity** : le site change régulièrement de nom de domaine. Si l'adresse par défaut (`https://wawacity.wine`) ne fonctionne plus, renseignez l'adresse en cours dans `/configure` ou dans `WAWACITY_URL`.

## ☁️ Cloudflare

Wawacity et Bookys sont protégés par Cloudflare, qui filtre les requêtes selon leur signature.

- **Wawacity** : l'addon envoie des en-têtes de navigateur par défaut (`User-Agent`, `Accept`, `Accept-Language`, voir `wawacity/utils/http_client.py`). Sans eux, le `User-Agent` par défaut d'httpx (`python-httpx/…`) provoque une **erreur HTTP 520**.
- **`ADDON_PASSWORD`** : la page de configuration demande le mot de passe, puis ajoute au lien d'installation un jeton dérivé de celui-ci (le mot de passe lui-même n'y figure pas). Le serveur vérifie ce jeton à chaque requête : un lien sans jeton valide n'obtient ni catalogue ni flux. Changer ou retirer un mot de passe invalide les liens générés avec lui : il faut alors réinstaller l'addon dans Stremio. Le lien d'installation reste un secret (il contient aussi vos clés API) : ne le partagez pas.
- **`PROXY_URL`** : sert à faire sortir les requêtes du scraper Wawacity par un **vrai proxy HTTP ou SOCKS** (par exemple un conteneur Cloudflare WARP, comme l'image `caomingjun/warp` : `PROXY_URL=http://warp:1080`). Ce n'est **pas** l'adresse de FlareSolverr, qui est une API et non un proxy (vous obtiendriez des erreurs 404).
- **`FLARESOLVERR_URL`** : utilisé **uniquement pour Bookys** (livres audio). Indiquez l'adresse du service **sans** `/v1` (l'addon l'ajoute lui-même), par exemple `http://flaresolverr:8191`.

## 🛠️ Comment ça marche

- Stremio appelle `/{b64config}/stream/{type}/{imdb_id}.json`.
	- `b64config` : configuration encodée (clé API AllDebrid, jeton TMDB, URL Wawacity…)
	- `type` : `movie` ou `series`
	- `imdb_id` : identifiant IMDB
- L'addon récupère le `title` et l'`year` via TMDB et `imdb_id`.
- L'addon utilise un système de scrapers avec cache intelligent et verrous distribués.
- `movie.py` scrape Wawacity pour les films et `series.py` pour les séries, avec prise en charge de 1fichier, Turbobit et Rapidgator. `audiobook.py` et `bookys.py` gèrent les livres audio. Chaque scraper retourne un JSON comme celui-ci :

```json
{
  "title": "Mission: Impossible - The Final Reckoning",
  "year": "2025",
  "results": [
    {
      "label": "WEB-DL 4K - MULTI (TRUEFRENCH)",
      "language": "MULTI (TRUEFRENCH)",
      "quality": "WEB-DL 4K",
      "size": "31.1 Go",
      "dl_protect": "https://dl-protect.link/...",
      "display_name": "Mission : Impossible – The Final Reckoning [WEB-DL 4K] - MULTI (TRUEFRENCH)"
    },
    {
      "label": "WEBRIP 720p - TRUEFRENCH",
      "language": "TRUEFRENCH",
      "quality": "WEBRIP 720p",
      "size": "4.5 Go",
      "dl_protect": "https://dl-protect.link/...",
      "display_name": "Mission : Impossible – The Final Reckoning [WEBRIP 720p] - TRUEFRENCH"
    },
    ...
  ]
}
```

- Pour chaque résultat, l'addon crée une source Stremio.
- Si une source est choisie, Stremio appelle `/resolve?link={DL_PROTECT_LINK}&b64config={BASE64_CONFIG}`, qui retourne un lien direct AllDebrid streamable dans l'application.

## 🐛 Debug

Remplacez `localhost:7000` par l'adresse de votre instance.

- **Santé** : `http://localhost:7000/health` — vérifie le serveur, la base de données, l'accès à Wawacity, le proxy (si `PROXY_URL` est défini) et MediaFlow. Le statut global est `healthy`, `degraded` ou `unhealthy`.
- **Routes `/debug/*`** : désactivées par défaut (réponse 404, absentes de `/docs`). Pour les utiliser, définissez `ENABLE_DEBUG_ROUTES=true` puis redémarrez l'app, et remettez-la à `false` ensuite. `/health` reste toujours actif.
- **Test de recherche** : `http://localhost:7000/debug/test-search?title={TITRE}&year={ANNEE}&type={film|serie|audiobook}` — les paramètres optionnels `title_fr` (titre français de repli) et `wawacity_url` (autre miroir) permettent d'affiner le test.
- **Test AllDebrid** : `http://localhost:7000/debug/test-alldebrid?link={LIEN_DL_PROTECT}&apikey={CLE_ALLDEBRID}`
- **Documentation de l'API** : `http://localhost:7000/docs`

Lecture rapide de `/health` :

| Message | Cause probable |
|---|---|
| `Wawacity HTTP 520` | Cloudflare rejette la requête (en-têtes ou IP) : voir la section « Cloudflare » |
| `Wawacity unreachable: CERTIFICATE_VERIFY_FAILED` | Ancien domaine ou page de blocage : vérifiez `WAWACITY_URL` |
| `Proxy error: 404 Not Found` | `PROXY_URL` pointe vers un service qui n'est pas un proxy (par exemple FlareSolverr) |

## 🐳 Build et déploiement

Le workflow GitHub Actions [`Docker Image CI`](.github/workflows/dockerbuild.yml) construit et publie l'image `ghcr.io/sfranzz/wawacity-stremio-addon` (architectures `linux/amd64` et `linux/arm64`) :

- à chaque **push** sur `main` ;
- à la demande, via **Run workflow** dans l'onglet Actions (`workflow_dispatch`).

Tags produits :

| Branche | Tags |
|---|---|
| `main` | `latest`, le numéro de version (`ADDON_MANIFEST["version"]` dans `wawacity/core/config.py`) et `main` |
| autre branche (lancement manuel via **Run workflow**) | le nom de la branche, avec `/` remplacé par `-` (ex. `sfranzz-improve_search`) |

L'application tourne avec un utilisateur sans privilèges (UID/GID `568`, l'utilisateur « apps » de TrueNAS). Au démarrage, `docker-entrypoint.sh` crée le dossier de données (`/app/data` par défaut) et lui attribue ce propriétaire, puis lance l'addon sans les droits root. Les variables `APP_UID` et `APP_GID` permettent de choisir un autre identifiant.

Pour déployer une nouvelle version, attendez que le workflow soit vert, puis récupérez à nouveau l'image (sur TrueNAS, avec la politique de pull « Always », un redémarrage de l'app suffit).

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
pytest tests
```

`requirements-dev.txt` ajoute les outils de test à `requirements.txt` ; l'image Docker n'installe que `requirements.txt`.

Les tests de recherche rejouent des enregistrements HTTP (`pytest-recording`, dossier `tests/cassettes`) sans aucun appel réseau : une requête absente de la cassette fait échouer le test. Pour réenregistrer une cassette volontairement, supprimez-la puis lancez le test concerné seul avec `--record-mode=once` (un test à la fois, pour ne pas surcharger Wawacity).

`tests/test_matching.py` teste uniquement la logique de choix du résultat de recherche (`wawacity/utils/matching.py`) : il ne fait aucun appel réseau.

## ⚠️ Disclaimer

Cet addon fait simplement l'intermédiaire entre un site web (Wawacity) et l'utilisateur via Stremio. Il ne stocke ni ne distribue aucun contenu. Le développeur n'approuve ni ne promeut l'accès à des contenus protégés par des droits d'auteur. Les utilisateurs sont seuls responsables du respect de toutes les lois applicables.

## 👤 Contributeurs

Merci à toutes les personnes contribuant à ce projet !

<a href="https://github.com/spel987/Wawacity-Stremio-Addon/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=spel987/Wawacity-Stremio-Addon" />
</a>
