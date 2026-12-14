"""Tests du proxy d'affiches : réseau simulé avec httpx.MockTransport (aucun appel réel)."""

import httpx
import pytest

from wawacity.utils import poster
from wawacity.utils.poster import PosterFetchError, fetch_poster

PUBLIC = "http://93.184.216.34"  # adresse publique littérale : pas de résolution DNS
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"x" * 16


def make_client(handler, calls=None):
    def wrapped(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(str(request.url))
        return handler(request)

    return httpx.AsyncClient(transport=httpx.MockTransport(wrapped))


def image_response(**kwargs) -> httpx.Response:
    return httpx.Response(200, headers={"content-type": "image/webp"}, content=WEBP, **kwargs)


async def expect_error(url, handler, status_code, calls=None):
    async with make_client(handler, calls) as client:
        with pytest.raises(PosterFetchError) as excinfo:
            await fetch_poster(url, client=client)
    assert excinfo.value.status_code == status_code, excinfo.value.reason


@pytest.mark.asyncio
async def test_fetches_a_public_image():
    async with make_client(lambda request: image_response()) as client:
        content, content_type = await fetch_poster(f"{PUBLIC}/p.webp", client=client)
    assert content == WEBP
    assert content_type == "image/webp"


@pytest.mark.asyncio
async def test_private_target_is_refused_without_any_request():
    calls = []
    await expect_error("http://192.168.1.90:30032/", lambda request: image_response(), 403, calls)
    assert calls == []


@pytest.mark.asyncio
async def test_redirect_to_a_private_address_is_refused():
    calls = []

    def handler(request):
        return httpx.Response(302, headers={"location": "http://192.168.1.90:30098/v1"})

    await expect_error(f"{PUBLIC}/p.webp", handler, 403, calls)
    assert calls == [f"{PUBLIC}/p.webp"]  # la cible interne n'est jamais contactée


@pytest.mark.asyncio
async def test_relative_redirect_on_the_same_public_host_is_followed():
    def handler(request):
        if request.url.path == "/old.webp":
            return httpx.Response(301, headers={"location": "/new.webp"})
        return image_response()

    async with make_client(handler) as client:
        content, _ = await fetch_poster(f"{PUBLIC}/old.webp", client=client)
    assert content == WEBP


@pytest.mark.asyncio
async def test_redirect_loop_gives_up():
    await expect_error(
        f"{PUBLIC}/a.webp",
        lambda request: httpx.Response(302, headers={"location": "/a.webp"}),
        502,
    )


@pytest.mark.asyncio
async def test_non_image_content_is_refused():
    def handler(request):
        return httpx.Response(200, headers={"content-type": "text/html"}, content=b"<html>login</html>")

    await expect_error(f"{PUBLIC}/p.webp", handler, 502)


@pytest.mark.asyncio
async def test_svg_is_refused():
    def handler(request):
        return httpx.Response(200, headers={"content-type": "image/svg+xml"}, content=b"<svg onload='x()'/>")

    await expect_error(f"{PUBLIC}/p.svg", handler, 502)


@pytest.mark.asyncio
async def test_generic_content_type_is_accepted_when_bytes_are_an_image():
    def handler(request):
        return httpx.Response(200, headers={"content-type": "application/octet-stream"}, content=WEBP)

    async with make_client(handler) as client:
        content, content_type = await fetch_poster(f"{PUBLIC}/p", client=client)
    assert content == WEBP
    assert content_type == "image/webp"


@pytest.mark.asyncio
async def test_generic_content_type_with_non_image_bytes_is_refused():
    def handler(request):
        return httpx.Response(200, headers={"content-type": "application/octet-stream"}, content=b'{"secret": 1}')

    await expect_error(f"{PUBLIC}/p", handler, 502)


@pytest.mark.asyncio
async def test_oversized_image_is_refused(monkeypatch):
    monkeypatch.setattr(poster, "MAX_POSTER_BYTES", 8)
    await expect_error(f"{PUBLIC}/p.webp", lambda request: image_response(), 502)


@pytest.mark.asyncio
async def test_declared_content_length_over_the_limit_is_refused(monkeypatch):
    monkeypatch.setattr(poster, "MAX_POSTER_BYTES", 1000)

    def handler(request):
        return httpx.Response(200, headers={"content-type": "image/webp", "content-length": "999999"}, content=b"x")

    await expect_error(f"{PUBLIC}/p.webp", handler, 502)


@pytest.mark.asyncio
async def test_upstream_error_status_is_a_bad_gateway():
    await expect_error(f"{PUBLIC}/p.webp", lambda request: httpx.Response(404), 502)


@pytest.mark.asyncio
async def test_network_failure_is_a_bad_gateway():
    def handler(request):
        raise httpx.ConnectError("boom")

    await expect_error(f"{PUBLIC}/p.webp", handler, 502)
