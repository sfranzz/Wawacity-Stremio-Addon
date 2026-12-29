"""ADDON_PASSWORD : jeton vérifié côté serveur (pas de réseau)."""

import base64
import json

import pytest

from wawacity.core import config as app_config
from wawacity.utils.auth import auth_token, is_authorized, is_valid_password, password_required
from wawacity.utils.validators import validate_config

BASE = {"alldebrid": "ad-key", "tmdb": "tmdb-key"}


def encode(config):
    return base64.b64encode(json.dumps(config).encode()).decode()


def test_no_password_configured_allows_everything():
    assert not password_required("")
    assert is_authorized({}, "")
    assert not password_required(" , ")
    # Sans mot de passe configuré, la route /verify-password répond "valid" avant cet appel ;
    # la fonction elle-même ne valide jamais rien par défaut.
    assert not is_valid_password("anything", " , ")


def test_password_list_and_spaces():
    raw = "alpha, beta ,,"
    assert password_required(raw)
    assert is_valid_password("alpha", raw)
    assert is_valid_password(" beta ", raw)
    assert not is_valid_password("gamma", raw)
    assert not is_valid_password("", raw)


def test_token_is_required_and_must_match_a_password():
    raw = "alpha,beta"
    assert is_authorized({"auth": auth_token("alpha")}, raw)
    assert is_authorized({"auth": auth_token("beta")}, raw)
    assert not is_authorized({}, raw)
    assert not is_authorized({"auth": ""}, raw)
    assert not is_authorized({"auth": 123}, raw)
    assert not is_authorized({"auth": auth_token("gamma")}, raw)
    assert not is_authorized({"auth": "alpha"}, raw)  # le mot de passe en clair n'est pas un jeton


def test_token_does_not_contain_the_password():
    token = auth_token("monMotDePasse")
    assert "monMotDePasse" not in token
    assert len(token) == 64


def test_validate_config_without_password(monkeypatch):
    monkeypatch.setattr(app_config, "ADDON_PASSWORD", "")
    assert validate_config(encode(BASE))


def test_validate_config_rejects_missing_or_bad_token(monkeypatch):
    monkeypatch.setattr(app_config, "ADDON_PASSWORD", "alpha")
    assert validate_config(encode(BASE)) is None
    assert validate_config(encode({**BASE, "auth": auth_token("wrong")})) is None


def test_validate_config_accepts_valid_token_and_keeps_it(monkeypatch):
    monkeypatch.setattr(app_config, "ADDON_PASSWORD", "alpha")
    config = validate_config(encode({**BASE, "auth": auth_token("alpha")}))
    assert config
    assert config["alldebrid"] == "ad-key"
    # gardé pour que les liens /resolve générés à partir de cette config restent autorisés
    assert config["auth"] == auth_token("alpha")


def test_changing_the_password_revokes_old_links(monkeypatch):
    link = encode({**BASE, "auth": auth_token("alpha")})
    monkeypatch.setattr(app_config, "ADDON_PASSWORD", "beta")
    assert validate_config(link) is None
