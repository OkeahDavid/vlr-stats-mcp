"""Shared configuration and helpers for VLR MCP tools."""

import time

import httpx
from bs4 import BeautifulSoup

BASE_URL = "https://www.vlr.gg"
HEADERS = {"User-Agent": "VLR-Stats-MCP/0.1.0 (esports stats bot)"}
TIMEOUT = httpx.Timeout(15.0)

# Small in-memory cache so repeated calls (and multi-request tools like
# head-to-head) don't hammer VLR.gg. Keyed by resolved URL, short TTL.
_CACHE_TTL = 60.0
_cache: dict[str, tuple[float, str]] = {}


def make_client() -> httpx.AsyncClient:
    """Build an async client.

    ``follow_redirects`` + a persistent cookie jar are required by some VLR.gg
    pages (notably ``/stats``, which 302s to itself after setting a cookie).
    """
    return httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT, follow_redirects=True)


async def fetch_html(url: str, params: dict | None = None,
                     client: httpx.AsyncClient | None = None) -> str:
    """Fetch a page as text, with a short-lived cache.

    Pass an existing ``client`` to reuse a connection/cookie jar across several
    requests; otherwise a throwaway client is created and closed.
    """
    key = str(httpx.URL(url).copy_merge_params(params or {}))
    now = time.monotonic()
    cached = _cache.get(key)
    if cached and now - cached[0] < _CACHE_TTL:
        return cached[1]

    owns_client = client is None
    if owns_client:
        client = make_client()
    try:
        response = await client.get(url, params=params)
        response.raise_for_status()
        text = response.text
    finally:
        if owns_client:
            await client.aclose()

    _cache[key] = (now, text)
    return text


async def fetch_soup(url: str, params: dict | None = None,
                     client: httpx.AsyncClient | None = None) -> BeautifulSoup:
    """Fetch a page and parse it with BeautifulSoup (lxml)."""
    return BeautifulSoup(await fetch_html(url, params=params, client=client), "lxml")


async def resolve_search(query: str, fragment: str,
                         client: httpx.AsyncClient | None = None) -> tuple[str | None, str | None]:
    """Resolve a search query to the first result whose href contains ``fragment``.

    VLR.gg search results are ``/search/r/<type>/<id>/idx`` redirect stubs, so the
    matched link is followed to its canonical page URL (e.g. ``/team/2/sentinels``).
    The fetched page is stashed in the cache so a follow-up fetch is free.

    Args:
        query: Search term (team or player name).
        fragment: Path fragment to match, e.g. ``"/team/"`` or ``"/player/"``.

    Returns:
        ``(canonical_url, display_name)`` or ``(None, None)`` if nothing matched.
    """
    owns_client = client is None
    if owns_client:
        client = make_client()
    try:
        soup = await fetch_soup(f"{BASE_URL}/search", params={"q": query}, client=client)
        link = soup.find(
            "a", class_="search-item",
            href=lambda x: x and fragment in x if x else False,
        )
        if not link:
            return None, None

        title = link.find("div", class_="search-item-title")
        name = title.text.strip() if title else query

        response = await client.get(f"{BASE_URL}{link.get('href', '')}")
        response.raise_for_status()
        canonical = str(response.url)
        _cache[canonical] = (time.monotonic(), response.text)
        return canonical, name
    finally:
        if owns_client:
            await client.aclose()
