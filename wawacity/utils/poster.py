import asyncio
import ipaddress
import socket
from base64 import urlsafe_b64encode, urlsafe_b64decode
from typing import Optional, Tuple
from urllib.parse import urlparse, urljoin

BOOKYS_POSTER_HOST = "bookys-ebooks.com"
OPENLIBRARY_COVER_HOST = "covers.openlibrary.org"

# --- Poster proxy limits ---
MAX_POSTER_BYTES = 10 * 1024 * 1024
MAX_POSTER_REDIRECTS = 3
POSTER_TIMEOUT = 15.0
_REDIRECT_CODES = (301, 302, 303, 307, 308)
_GENERIC_CONTENT_TYPES = ("", "application/octet-stream", "binary/octet-stream")


def encode_poster_source(url: str) -> str:
    return urlsafe_b64encode(url.encode("utf-8")).decode("ascii").rstrip("=")


def decode_poster_source(token: str) -> Optional[str]:
    if not token:
        return None

    try:
        padded = token + "=" * (-len(token) % 4)
        decoded = urlsafe_b64decode(padded).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None

    parsed = urlparse(decoded)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None

    return decoded


def is_bookys_poster_url(url: str) -> bool:
    if not url:
        return False
    return BOOKYS_POSTER_HOST in urlparse(url).netloc.lower()


def should_proxy_poster(url: str) -> bool:
    if not url:
        return False
    host = urlparse(url).netloc.lower()
    if OPENLIBRARY_COVER_HOST in host:
        return False
    if BOOKYS_POSTER_HOST in host:
        return False
    return True


def poster_proxy_url(addon_base_url: str, original_url: str) -> str:
    if not original_url or not addon_base_url:
        return original_url or ""

    if "/poster/" in original_url:
        return original_url

    if not should_proxy_poster(original_url):
        return original_url

    token = encode_poster_source(original_url)
    return f"{addon_base_url.rstrip('/')}/poster/{token}"


# --- Poster proxy: SSRF protection ---
def is_public_ip(value: str) -> bool:
    """True only for globally routable addresses (no loopback, LAN, link-local, CGNAT...)."""
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global


async def is_public_http_url(url: str) -> bool:
    """True if `url` is http(s) and every address its host resolves to is public."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False

    host = parsed.hostname
    if not host:
        return False

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError:
        return False

    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        return is_public_ip(host)

    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return False

    addresses = {info[4][0].split("%")[0] for info in infos}
    return bool(addresses) and all(is_public_ip(address) for address in addresses)


def sniff_image_type(data: bytes) -> Optional[str]:
    """Detect common raster image formats from their magic bytes (SVG is never accepted)."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


class PosterFetchError(Exception):
    """Raised when a poster cannot (or must not) be proxied."""

    def __init__(self, status_code: int, reason: str):
        super().__init__(reason)
        self.status_code = status_code
        self.reason = reason


async def fetch_poster(url: str, client=None) -> Tuple[bytes, str]:
    """Download a poster for the /poster proxy. Returns (content, content_type).

    Safety rules: public http(s) targets only (checked again on every redirect),
    redirects followed manually (max MAX_POSTER_REDIRECTS), image content only,
    body streamed and capped at MAX_POSTER_BYTES.
    """
    if client is None:
        from wawacity.utils.http_client import http_client

        client = await http_client.get_client()

    current = url
    for _ in range(MAX_POSTER_REDIRECTS + 1):
        if not await is_public_http_url(current):
            raise PosterFetchError(403, "target is not a public http(s) address")

        try:
            async with client.stream(
                "GET", current, follow_redirects=False, timeout=POSTER_TIMEOUT
            ) as response:
                if response.status_code in _REDIRECT_CODES:
                    location = response.headers.get("location")
                    if not location:
                        raise PosterFetchError(502, "redirect without location")
                    current = urljoin(current, location)
                    continue

                if response.status_code != 200:
                    raise PosterFetchError(502, f"upstream status {response.status_code}")

                content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
                if content_type == "image/svg+xml":
                    raise PosterFetchError(502, "svg images are not proxied")
                if content_type and not content_type.startswith("image/") and content_type not in _GENERIC_CONTENT_TYPES:
                    raise PosterFetchError(502, "upstream content is not an image")

                declared = response.headers.get("content-length", "")
                if declared.isdigit() and int(declared) > MAX_POSTER_BYTES:
                    raise PosterFetchError(502, "image too large")

                chunks = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > MAX_POSTER_BYTES:
                        raise PosterFetchError(502, "image too large")
                    chunks.append(chunk)

                content = b"".join(chunks)
                if not content_type.startswith("image/"):
                    content_type = sniff_image_type(content) or ""
                    if not content_type:
                        raise PosterFetchError(502, "upstream content is not an image")
                return content, content_type
        except PosterFetchError:
            raise
        except Exception as e:
            raise PosterFetchError(502, f"upstream request failed: {type(e).__name__}")

    raise PosterFetchError(502, "too many redirects")
