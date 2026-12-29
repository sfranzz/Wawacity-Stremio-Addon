"""Classement des sources par disponibilité de l'hébergeur (pas de réseau)."""

from wawacity.utils.hoster_health import (
    RANK_DEPRIORITIZED,
    RANK_OK,
    RANK_UNKNOWN,
    hoster_key,
    hoster_rank,
    parse_alldebrid_hosts,
)

HOSTS_RESPONSE = {
    "status": "success",
    "data": {
        "hosts": {
            "rapidgator": {"name": "rapidgator", "domains": ["rapidgator.net", "rg.to"], "status": True},
            "turbobit": {"name": "turbobit", "domains": ["turbobit.net"]},
            "nitroflare": {"name": "nitroflare", "domains": ["nitroflare.com"], "status": False},
        }
    },
}


def test_hoster_key_matches_names_and_domains():
    assert hoster_key("Dailyuploads") == "dailyuploads"
    assert hoster_key("dailyuploads.net") == "dailyuploads"
    assert hoster_key("https://uploady.to/d34gxzcebwk3") == "uploady"
    assert hoster_key("https://www.rapidgator.net/file/x") == "rapidgator"
    assert hoster_key("1Fichier") == "1fichier"
    assert hoster_key(None) == ""


def test_parse_hosts_indexes_names_and_domains():
    hosts = parse_alldebrid_hosts(HOSTS_RESPONSE)
    assert hosts["rapidgator"] is True
    assert hosts["rg"] is True
    assert hosts["turbobit"] is True  # pas de champ status : considéré en ligne
    assert hosts["nitroflare"] is False


def test_rank():
    hosts = parse_alldebrid_hosts(HOSTS_RESPONSE)
    assert hoster_rank("Rapidgator", hosts, set()) == RANK_OK
    assert hoster_rank("Nitroflare", hosts, set()) == RANK_DEPRIORITIZED  # en panne
    assert hoster_rank("Dailyuploads", hosts, set()) == RANK_DEPRIORITIZED  # non supporté
    assert hoster_rank("Turbobit", hosts, {"turbobit"}) == RANK_DEPRIORITIZED  # échec récent
    assert hoster_rank("Uploady", None, set()) == RANK_UNKNOWN  # liste indisponible
    assert hoster_rank("Uploady", None, {"uploady"}) == RANK_DEPRIORITIZED
    assert hoster_rank("", hosts, set()) == RANK_UNKNOWN


def test_sorting_is_stable_and_keeps_quality_order():
    hosts = parse_alldebrid_hosts(HOSTS_RESPONSE)
    results = [
        {"quality": "4K", "hoster": "Dailyuploads"},
        {"quality": "4K", "hoster": "Rapidgator"},
        {"quality": "1080p", "hoster": "Uploady"},
        {"quality": "1080p", "hoster": "Turbobit"},
    ]
    ordered = sorted(results, key=lambda r: hoster_rank(r["hoster"], hosts, set()))
    assert [(r["quality"], r["hoster"]) for r in ordered] == [
        ("4K", "Rapidgator"),
        ("1080p", "Turbobit"),
        ("4K", "Dailyuploads"),
        ("1080p", "Uploady"),
    ]
