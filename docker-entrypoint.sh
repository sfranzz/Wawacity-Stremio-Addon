#!/bin/sh
# Démarre en root uniquement pour préparer les dossiers de données, puis lance
# l'application avec un utilisateur sans privilèges (UID/GID 568 par défaut,
# l'utilisateur « apps » de TrueNAS SCALE ; modifiable via APP_UID / APP_GID).
set -e

APP_UID="${APP_UID:-568}"
APP_GID="${APP_GID:-568}"

if [ "$(id -u)" = "0" ]; then
    for dir in "$(dirname "${DATABASE_PATH:-/app/data/wawacity-addon.db}")" "${AUDIO_CACHE_DIR:-/app/data/audio_cache}"; do
        mkdir -p "$dir"
        chown -R "$APP_UID:$APP_GID" "$dir" || echo "warning: could not chown $dir" >&2
    done
    exec setpriv --reuid="$APP_UID" --regid="$APP_GID" --clear-groups "$@"
fi

exec "$@"
