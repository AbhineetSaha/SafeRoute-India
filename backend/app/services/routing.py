"""
Routing service — fetches alternative routes from the configured provider.
Supports OSRM (self-hosted or public demo), Google Maps, and OpenRouteService.
"""
import math
import hashlib
from typing import List, Dict, Any, Optional, Tuple
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()

# Earth radius for Haversine
_R = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * _R * math.asin(math.sqrt(a))


def route_cache_key(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> str:
    raw = f"{origin_lat:.5f},{origin_lon:.5f},{dest_lat:.5f},{dest_lon:.5f}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def polyline_length_km(coords: List[Tuple[float, float]]) -> float:
    """Total route length from a list of (lat, lon) tuples."""
    total = 0.0
    for i in range(1, len(coords)):
        total += haversine_km(coords[i - 1][0], coords[i - 1][1], coords[i][0], coords[i][1])
    return total


# ---------------------------------------------------------------------------
# OSRM provider
# ---------------------------------------------------------------------------

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
async def _fetch_osrm_routes(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    alternatives: int = 3,
) -> List[Dict[str, Any]]:
    """
    Call OSRM Route service. Returns list of route dicts with geometry decoded.
    OSRM coordinate format: lon,lat (note the order).
    """
    url = (
        f"{settings.osrm_base_url}/route/v1/driving/"
        f"{origin_lon},{origin_lat};{dest_lon},{dest_lat}"
        f"?alternatives={alternatives}&steps=true&geometries=geojson&overview=full"
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        data = resp.json()

    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError(f"OSRM returned no routes: {data.get('code')}")

    routes = []
    for i, r in enumerate(data["routes"]):
        # GeoJSON coordinates are [lon, lat] — flip to [lat, lon]
        coords = [(pt[1], pt[0]) for pt in r["geometry"]["coordinates"]]

        # Extract step-level instructions
        instructions = []
        for leg in r.get("legs", []):
            for step in leg.get("steps", []):
                maneuver = step.get("maneuver", {})
                mtype = maneuver.get("type", "")
                modifier = maneuver.get("modifier", "")
                name = step.get("name") or "unnamed road"
                dist = step.get("distance", 0)
                if mtype:
                    instructions.append(
                        f"{mtype.replace('_', ' ').title()} {modifier} onto {name} "
                        f"({dist / 1000:.1f} km)"
                    )

        routes.append(
            {
                "route_index": i,
                "geometry": coords,
                "distance_km": r["distance"] / 1000,
                "duration_minutes": r["duration"] / 60,
                "summary": r.get("legs", [{}])[0].get("summary", f"Route {i + 1}"),
                "instructions": instructions[:20],  # cap for response size
            }
        )

    return routes


# ---------------------------------------------------------------------------
# Google Maps provider
# ---------------------------------------------------------------------------

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
async def _fetch_google_routes(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    alternatives: int = 3,
    departure_hour: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Call Google Maps Directions API."""
    import polyline as pl  # pip install polyline

    url = "https://maps.googleapis.com/maps/api/directions/json"
    params = {
        "origin": f"{origin_lat},{origin_lon}",
        "destination": f"{dest_lat},{dest_lon}",
        "alternatives": "true",
        "key": settings.google_maps_api_key,
        "region": "in",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    if data.get("status") != "OK" or not data.get("routes"):
        raise ValueError(f"Google Maps returned: {data.get('status')}")

    routes = []
    for i, r in enumerate(data["routes"][:alternatives]):
        encoded = r["overview_polyline"]["points"]
        coords = pl.decode(encoded)  # returns list of (lat, lon)

        instructions = []
        for leg in r.get("legs", []):
            for step in leg.get("steps", []):
                html = step.get("html_instructions", "")
                dist = step.get("distance", {}).get("text", "")
                # Strip basic HTML tags
                import re
                clean = re.sub(r"<[^>]+>", " ", html).strip()
                instructions.append(f"{clean} ({dist})")

        legs = r.get("legs", [])
        total_dist = sum(l["distance"]["value"] for l in legs) / 1000
        total_dur = sum(l["duration"]["value"] for l in legs) / 60

        routes.append(
            {
                "route_index": i,
                "geometry": coords,
                "distance_km": total_dist,
                "duration_minutes": total_dur,
                "summary": r.get("summary", f"Route {i + 1}"),
                "instructions": instructions[:20],
            }
        )

    return routes


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

async def get_routes(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    alternatives: int = 3,
    departure_hour: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Fetch routes from the configured provider."""
    provider = settings.routing_provider

    logger.info(
        "fetching_routes",
        provider=provider,
        origin=(origin_lat, origin_lon),
        destination=(dest_lat, dest_lon),
    )

    if provider == "google":
        if not settings.google_maps_api_key:
            raise ValueError("GOOGLE_MAPS_API_KEY not configured")
        return await _fetch_google_routes(
            origin_lat, origin_lon, dest_lat, dest_lon, alternatives, departure_hour
        )

    # Default: OSRM with fallback to Google if configured
    try:
        return await _fetch_osrm_routes(
            origin_lat, origin_lon, dest_lat, dest_lon, alternatives
        )
    except Exception as osrm_err:
        if settings.google_maps_api_key:
            logger.warning(
                "osrm_failed_falling_back_to_google",
                error=str(osrm_err),
            )
            return await _fetch_google_routes(
                origin_lat, origin_lon, dest_lat, dest_lon, alternatives, departure_hour
            )
        raise
