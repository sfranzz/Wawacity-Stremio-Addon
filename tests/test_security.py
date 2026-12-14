"""Tests (sans réseau) : règles anti-SSRF du proxy d'affiches et masquage des secrets."""

import asyncio
import base64

from wawacity.utils.poster import is_public_http_url, is_public_ip, sniff_image_type
from wawacity.utils.redact import PLACEHOLDER, redact_path, redact_text


def _b64_config() -> str:
    raw = '{"alldebrid":"abcdefghijklmnopqrstuvwxyz123456","tmdb":"eyJhbGciOiJIUzI1NiJ9.payload.signature"}'
    return base64.b64encode(raw.encode()).decode()


# --- is_public_ip ---
def test_public_addresses_are_accepted():
    for value in ("93.184.216.34", "8.8.8.8", "2606:4700:4700::1111", "::ffff:8.8.8.8"):
        assert is_public_ip(value), value


def test_private_loopback_and_special_addresses_are_refused():
    for value in (
        "127.0.0.1",
        "0.0.0.0",
        "10.1.2.3",
        "172.16.0.1",
        "192.168.1.90",
        "169.254.169.254",  # métadonnées cloud
        "100.64.1.1",  # CGNAT, plage de Tailscale
        "::1",
        "fe80::1",
        "fc00::1",
        "::ffff:127.0.0.1",
        "not-an-ip",
        "",
    ):
        assert not is_public_ip(value), value


# --- is_public_http_url (adresses littérales : aucun accès DNS externe) ---
def _check(url: str) -> bool:
    return asyncio.run(is_public_http_url(url))


def test_urls_to_internal_services_are_refused():
    for url in (
        "http://127.0.0.1:8080/x",
        "http://192.168.1.90:30032/",
        "http://192.168.1.90:30098/v1",
        "http://[::1]/",
        "http://localhost:30098/",
        "http://user@127.0.0.1/",
        "http://2130706433/",  # 127.0.0.1 en décimal
    ):
        assert not _check(url), url


def test_non_http_schemes_and_malformed_urls_are_refused():
    for url in ("ftp://93.184.216.34/x", "file:///etc/passwd", "http:///x", "gopher://93.184.216.34/", ""):
        assert not _check(url), url


def test_public_ip_url_is_accepted():
    assert _check("http://93.184.216.34/p.webp")
    assert _check("https://93.184.216.34:8443/p.webp")


# --- sniff_image_type ---
def test_sniff_image_type():
    assert sniff_image_type(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert sniff_image_type(b"\xff\xd8\xff\xe0abc") == "image/jpeg"
    assert sniff_image_type(b"\x89PNG\r\n\x1a\nabc") == "image/png"
    assert sniff_image_type(b"GIF89a....") == "image/gif"
    assert sniff_image_type(b"<svg xmlns='http://www.w3.org/2000/svg'></svg>") is None
    assert sniff_image_type(b"") is None


# --- redact_path ---
def test_redact_path_hides_the_encoded_config():
    config = _b64_config()
    assert redact_path(f"/{config}/manifest.json") == f"/{PLACEHOLDER}/manifest.json"
    assert redact_path(f"/{config}/stream/movie/tt0111161.json") == f"/{PLACEHOLDER}/stream/movie/tt0111161.json"


def test_redact_path_keeps_normal_paths():
    for path in (
        "/health",
        "/resolve",
        "/configure",
        "/cached-audio/0123456789abcdef0123456789abcdef",
        "/the-boys-saison-1-vf-hd-with-a-very-long-lowercase-slug-here",
        "/static/favicon.png",
    ):
        assert redact_path(path) == path, path


# --- redact_text ---
def test_redact_text_hides_api_keys_tokens_and_passwords():
    assert redact_text("GET https://api.example/v4/link?agent=Wawacity&apikey=SECRET123&link=abc") == (
        "GET https://api.example/v4/link?agent=Wawacity&apikey=***&link=abc"
    )
    assert redact_text("Authorization: Bearer abc.def-ghi_jkl") == "Authorization: Bearer ***"
    assert redact_text("/verify-password?password=hunter2") == "/verify-password?password=***"
    assert redact_text("mediaflow api_password=topsecret done") == "mediaflow api_password=*** done"


def test_redact_text_hides_encoded_config_in_urls():
    config = _b64_config()
    message = f"Exception for http://nas:17000/{config}/stream/movie/tt1.json"
    redacted = redact_text(message)
    assert config not in redacted
    assert f"/{PLACEHOLDER}/stream/movie/tt1.json" in redacted


def test_redact_text_leaves_normal_messages_alone():
    for message in (
        "Searching film: https://wawacity.wine/?p=films&search=La+Belle+Verte&year=1996",
        "Marked as dead for 604800s: https://dl-protect.link/7a9ce2d5?fn=Q3JlZXBzaG93...",
        "No match for 'The Boys'",
        "",
    ):
        assert redact_text(message) == message, message
