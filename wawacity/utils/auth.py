"""Protection de l'addon par ADDON_PASSWORD.

Quand ADDON_PASSWORD est défini, chaque configuration doit contenir un champ ``auth`` :
un jeton dérivé du mot de passe (HMAC-SHA256), remis par /verify-password. Le serveur
le vérifie à chaque requête (manifest, catalogue, meta, stream, resolve). Le mot de
passe lui-même n'apparaît jamais dans le lien d'installation.
"""

import hashlib
import hmac
from typing import List, Optional

AUTH_FIELD = "auth"
_AUTH_CONTEXT = b"wawacity-addon-config-v1"


def configured_passwords(raw: Optional[str] = None) -> List[str]:
    if raw is None:
        from wawacity.core import config

        raw = config.ADDON_PASSWORD
    return [password.strip() for password in (raw or "").split(",") if password.strip()]


def password_required(raw: Optional[str] = None) -> bool:
    return bool(configured_passwords(raw))


def auth_token(password: str) -> str:
    return hmac.new(password.encode("utf-8"), _AUTH_CONTEXT, hashlib.sha256).hexdigest()


def is_valid_password(password: str, raw: Optional[str] = None) -> bool:
    candidate = (password or "").strip().encode("utf-8")
    return any(
        hmac.compare_digest(candidate, expected.encode("utf-8"))
        for expected in configured_passwords(raw)
    )


def is_authorized(config: dict, raw: Optional[str] = None) -> bool:
    """True si aucun mot de passe n'est configuré, ou si le jeton de la config est valide."""
    passwords = configured_passwords(raw)
    if not passwords:
        return True

    token = config.get(AUTH_FIELD)
    if not isinstance(token, str) or not token:
        return False

    return any(hmac.compare_digest(token, auth_token(password)) for password in passwords)
