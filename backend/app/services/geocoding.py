"""
Geocoding helper — resolve place names to coordinates using Nominatim (OSM).
Self-hosted Nominatim or the public endpoint with a proper User-Agent.
"""
import httpx
from typing import Optional, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential
from app.core.config import get_settings

settings = get_settings()

_NOMINATIM_URL = "https://nominatim.openstreetmap.org"
_HEADERS = {"User-Agent": f"SafeRouteIndia/{settings.app_version} (github.com/saferoute-india)"}


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
async def reverse_geocode(lat: float, lon: float) -> Optional[str]:
    """Return a human-readable address for lat/lon."""
    async with httpx.AsyncClient(headers=_HEADERS, timeout=8.0) as client:
        resp = await client.get(
            f"{_NOMINATIM_URL}/reverse",
            params={"lat": lat, "lon": lon, "format": "json", "countrycodes": "in"},
        )
        resp.raise_for_status()
        data = resp.json()
    return data.get("display_name")


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
async def forward_geocode(query: str) -> Optional[Tuple[float, float]]:
    """Return (lat, lon) for a place name query."""
    async with httpx.AsyncClient(headers=_HEADERS, timeout=8.0) as client:
        resp = await client.get(
            f"{_NOMINATIM_URL}/search",
            params={"q": query, "format": "json", "countrycodes": "in", "limit": 1},
        )
        resp.raise_for_status()
        results = resp.json()
    if results:
        r = results[0]
        return float(r["lat"]), float(r["lon"])
    return None
