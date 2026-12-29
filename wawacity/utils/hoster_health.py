"""Disponibilité des hébergeurs, pour classer les sources des plus fiables aux moins fiables.

Deux signaux :
- la liste des hébergeurs d'AllDebrid (supportés, en ligne ou non), en cache 1 h ;
- les échecs réels de lecture (« hébergeur non supporté / indisponible »),
  mémorisés en base pendant HOSTER_FAILURE_TTL (24 h par défaut).
"""

import re
import time
from typing import Dict, Iterable, Optional, Set
from urllib.parse import urlparse

from wawacity.core.config import DATABASE_TYPE
from wawacity.utils.logger import logger

RANK_OK = 0
RANK_UNKNOWN = 1
RANK_DEPRIORITIZED = 2

HOSTS_CACHE_TTL = 3600
_FAILURE_PREFIX = "hosterfail:"

# Erreurs de /link/unlock qui visent l'hébergeur, pas un fichier précis
HOSTER_ERROR_CODES = {
    "LINK_HOST_NOT_SUPPORTED",
    "LINK_NOT_SUPPORTED",
    "LINK_HOST_UNAVAILABLE",
    "LINK_HOST_FULL",
    "LINK_HOST_LIMIT_REACHED",
}

_hosts_cache: Dict[str, object] = {"expires": 0.0, "hosts": None}


def hoster_key(name: Optional[str]) -> str:
    """« Dailyuploads », « dailyuploads.net », « uploady.to » -> « dailyuploads », « uploady »."""
    value = (name or "").strip().lower()
    if not value:
        return ""
    if "://" in value:
        value = urlparse(value).hostname or ""
    if "." in value:
        parts = [p for p in value.split(".") if p and p != "www"]
        value = parts[-2] if len(parts) >= 2 else (parts[0] if parts else "")
    return re.sub(r"[^a-z0-9]", "", value)


def parse_alldebrid_hosts(data: dict) -> Dict[str, bool]:
    """Réponse de /hosts -> {clé hébergeur: en ligne ?}, en indexant aussi chaque domaine."""
    hosts = ((data or {}).get("data") or {}).get("hosts") or {}
    result: Dict[str, bool] = {}
    for key, info in hosts.items():
        info = info if isinstance(info, dict) else {}
        up = info.get("status", True) is not False
        names = [key, info.get("name")] + list(info.get("domains") or [])
        for name in names:
            normalized = hoster_key(name)
            if normalized:
                result[normalized] = result.get(normalized, False) or up
    return result


async def get_alldebrid_hosts(fetch) -> Optional[Dict[str, bool]]:
    """Liste des hébergeurs AllDebrid (cache mémoire 1 h). `fetch` renvoie la réponse JSON de /hosts."""
    now = time.time()
    if _hosts_cache["hosts"] is not None and _hosts_cache["expires"] > now:
        return _hosts_cache["hosts"]  # type: ignore[return-value]
    try:
        data = await fetch()
        hosts = parse_alldebrid_hosts(data) if data and data.get("status") == "success" else None
    except Exception as e:
        logger.warning(f"AllDebrid hosts list unavailable: {type(e).__name__}")
        hosts = None
    # En cas d'échec, on réessaie dans 5 minutes plutôt qu'à chaque requête
    _hosts_cache["hosts"] = hosts
    _hosts_cache["expires"] = now + (HOSTS_CACHE_TTL if hosts else 300)
    return hosts


async def record_hoster_failure(database, name: str, ttl: int) -> None:
    key = hoster_key(name)
    if not key:
        return
    params = {"cache_key": f"{_FAILURE_PREFIX}{key}", "content": "1", "expires_at": int(time.time() + ttl)}
    if DATABASE_TYPE == "sqlite":
        query = "INSERT OR REPLACE INTO content_cache (cache_key, content, expires_at) VALUES (:cache_key, :content, :expires_at)"
    else:
        query = """INSERT INTO content_cache (cache_key, content, expires_at) VALUES (:cache_key, :content, :expires_at)
                   ON CONFLICT (cache_key) DO UPDATE SET content = :content, expires_at = :expires_at"""
    await database.execute(query, params)
    logger.log("ALLDEBRID", f"Hoster '{key}' marked as failing for {ttl}s")


async def recently_failed_hosters(database) -> Set[str]:
    rows = await database.fetch_all(
        "SELECT cache_key FROM content_cache WHERE cache_key LIKE :prefix AND expires_at > :now",
        {"prefix": f"{_FAILURE_PREFIX}%", "now": int(time.time())},
    )
    return {row["cache_key"][len(_FAILURE_PREFIX):] for row in rows}


def hoster_rank(name: Optional[str], hosts: Optional[Dict[str, bool]], failed: Iterable[str]) -> int:
    key = hoster_key(name)
    if not key:
        return RANK_UNKNOWN
    if key in set(failed):
        return RANK_DEPRIORITIZED
    if hosts is None:
        return RANK_UNKNOWN
    if key not in hosts or not hosts[key]:
        return RANK_DEPRIORITIZED
    return RANK_OK
