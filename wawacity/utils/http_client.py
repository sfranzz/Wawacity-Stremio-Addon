import httpx
from typing import Optional, Dict, Any
from wawacity.core.config import PROXY_URL

# --- Default browser-like headers (Cloudflare rejects the default python-httpx UA) ---
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}

class HTTPClient:
    
    _instance: Optional['HTTPClient'] = None
    _client: Optional[httpx.AsyncClient] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    # --- Client initialization ---
    async def get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            proxies = {"all://": PROXY_URL} if PROXY_URL else None
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(15.0),
                proxies=proxies,
                follow_redirects=True,
                headers=DEFAULT_HEADERS,
                limits=httpx.Limits(max_connections=None, max_keepalive_connections=None)
            )
        return self._client
    
    # --- HTTP methods ---
    async def get(self, url: str, **kwargs) -> httpx.Response:
        client = await self.get_client()
        return await client.get(url, **kwargs)
    
    async def post(self, url: str, **kwargs) -> httpx.Response:
        client = await self.get_client()
        return await client.post(url, **kwargs)
    
    # --- Cleanup ---
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

# --- Global instance ---
http_client = HTTPClient()