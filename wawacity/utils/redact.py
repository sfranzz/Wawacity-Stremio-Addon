"""Masquage des secrets (clés API, configuration encodée) avant écriture dans les logs.

La configuration Stremio (clé AllDebrid, jeton TMDB, mot de passe MediaFlow) est
encodée en base64 dans le chemin des URLs : `/{b64config}/stream/...`. Ce n'est pas
du chiffrement, donc elle ne doit jamais apparaître dans les logs.
"""

import re

PLACEHOLDER = "<config>"

# Segment de chemin ressemblant à une configuration base64 : long, avec au moins
# une majuscule (une vraie configuration en contient quasi toujours ; un slug de
# titre en minuscules, même long et avec des chiffres, n'est pas masqué).
_B64_SEGMENT = re.compile(r"^(?=[A-Za-z0-9_\-=+%]*[A-Z])[A-Za-z0-9_\-=+%]{40,}$")

_B64_IN_TEXT = re.compile(
    r"(?<=/)(?=[A-Za-z0-9_\-=+%]*[A-Z])[A-Za-z0-9_\-=+%]{40,}(?=[/?\s'\"]|$)"
)
_SECRET_PARAM = re.compile(
    r"(?i)\b(api[_-]?key|api[_-]?password|password|access[_-]?token|token)=([^&\s'\"]+)"
)
_BEARER = re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=\-]+")


def redact_path(path: str) -> str:
    """Remplace chaque segment de chemin qui ressemble à une configuration base64."""
    return "/".join(PLACEHOLDER if _B64_SEGMENT.match(part) else part for part in path.split("/"))


def redact_text(text: str) -> str:
    """Masque clés API, jetons, mots de passe et segments base64 dans un message de log."""
    if not text:
        return text
    text = _SECRET_PARAM.sub(lambda m: f"{m.group(1)}=***", text)
    text = _BEARER.sub(lambda m: f"{m.group(1)}***", text)
    return _B64_IN_TEXT.sub(PLACEHOLDER, text)
