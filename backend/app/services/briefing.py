"""
AI-powered route safety briefing service.

Generates natural-language safety briefings for routes using:
1. LLM (Anthropic Claude or OpenAI) when configured
2. Template-based fallback when no LLM is available

Consumes accident data, segment risks, and POI proximity to produce
actionable warnings and recommendations.
"""
import json
import math
import hashlib
from datetime import date
from typing import List, Dict, Any, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import logger
from app.schemas.briefing import SafetyBriefing, DangerZone

settings = get_settings()

_PEAK_HOURS = {7, 8, 18, 19, 20, 21}
_NIGHT_HOURS = {22, 23, 0, 1, 2, 3, 4}

# SQL to get clustered accident data along a route
_CLUSTERED_ACCIDENTS_SQL = text(
    """
    SELECT
        ROUND(a.latitude::numeric / 0.005) * 0.005 AS cluster_lat,
        ROUND(a.longitude::numeric / 0.005) * 0.005 AS cluster_lon,
        COUNT(*) AS accident_count,
        COUNT(*) FILTER (WHERE a.severity = 'fatal') AS fatal_count,
        COUNT(*) FILTER (WHERE a.severity = 'grievous') AS grievous_count,
        mode() WITHIN GROUP (ORDER BY a.cause) AS dominant_cause,
        mode() WITHIN GROUP (ORDER BY a.accident_hour) AS peak_hour,
        mode() WITHIN GROUP (ORDER BY a.weather_condition) AS common_weather
    FROM accidents a
    WHERE ST_DWithin(
        a.geom::geography,
        ST_SetSRID(ST_GeomFromText(:route_wkt), 4326)::geography,
        200
    )
    AND a.accident_date >= CURRENT_DATE - INTERVAL '3 years'
    GROUP BY cluster_lat, cluster_lon
    HAVING COUNT(*) >= 2
    ORDER BY
        COUNT(*) FILTER (WHERE a.severity = 'fatal') DESC,
        COUNT(*) DESC
    LIMIT 20
    """
)


async def generate_briefing(
    db: AsyncSession,
    route_geometry: List[Tuple[float, float]],
    departure_hour: Optional[int] = None,
    women_safety_mode: bool = False,
) -> SafetyBriefing:
    """Generate a safety briefing for a route."""
    # Build WKT
    pairs = ", ".join(f"{lon} {lat}" for lat, lon in route_geometry)
    route_wkt = f"LINESTRING({pairs})"

    # Fetch clustered accident data
    result = await db.execute(
        _CLUSTERED_ACCIDENTS_SQL,
        {"route_wkt": route_wkt},
    )
    clusters = result.fetchall()

    # Build danger zones from clusters
    danger_zones = []
    for cluster in clusters[:5]:  # top 5 danger zones
        severity = "high" if cluster.fatal_count > 0 else "moderate" if cluster.grievous_count > 0 else "low"
        cause_text = _format_cause(cluster.dominant_cause)
        reason_parts = [f"{cluster.accident_count} accidents"]
        if cluster.fatal_count > 0:
            reason_parts.append(f"{cluster.fatal_count} fatal")
        if cause_text:
            reason_parts.append(f"mostly {cause_text}")

        danger_zones.append(DangerZone(
            location_description=f"Near {cluster.cluster_lat:.3f}N, {cluster.cluster_lon:.3f}E",
            latitude=float(cluster.cluster_lat),
            longitude=float(cluster.cluster_lon),
            reason=", ".join(reason_parts),
            severity=severity,
        ))

    # Try LLM briefing first, fall back to template
    if settings.llm_provider != "none" and settings.llm_api_key:
        try:
            return await _llm_briefing(
                clusters, danger_zones, departure_hour, women_safety_mode, route_geometry
            )
        except Exception as e:
            logger.warning("llm_briefing_failed", error=str(e))

    return _template_briefing(clusters, danger_zones, departure_hour, women_safety_mode)


def _format_cause(cause: Optional[str]) -> str:
    if not cause:
        return ""
    return cause.replace("_", " ")


def _template_briefing(
    clusters: list,
    danger_zones: List[DangerZone],
    departure_hour: Optional[int],
    women_safety_mode: bool,
) -> SafetyBriefing:
    """Generate a rule-based briefing without LLM."""
    warnings: List[str] = []
    recommendations: List[str] = []

    total_accidents = sum(c.accident_count for c in clusters)
    total_fatal = sum(c.fatal_count for c in clusters)
    total_grievous = sum(c.grievous_count for c in clusters)

    # Collect dominant causes
    cause_counts: Dict[str, int] = {}
    for c in clusters:
        if c.dominant_cause:
            cause_counts[c.dominant_cause] = cause_counts.get(c.dominant_cause, 0) + c.accident_count

    top_cause = max(cause_counts, key=cause_counts.get) if cause_counts else None

    # Summary
    if total_accidents == 0:
        summary = "This route has a clean safety record with no significant accident clusters in the past 3 years."
    elif total_fatal > 0:
        summary = (
            f"This route passes through {len(danger_zones)} danger zone{'s' if len(danger_zones) > 1 else ''} "
            f"with {total_accidents} recorded accidents, including {total_fatal} fatal incident{'s' if total_fatal > 1 else ''}. "
            "Exercise heightened caution."
        )
    else:
        summary = (
            f"This route has {total_accidents} recorded accidents across "
            f"{len(danger_zones)} area{'s' if len(danger_zones) > 1 else ''} of concern. "
            "Moderate caution advised."
        )

    # Cause-specific warnings
    if top_cause == "over_speeding":
        warnings.append("Speed-related accidents are common on this route")
        recommendations.append("Maintain speed limits strictly, especially on straight stretches")
    elif top_cause == "drunk_driving":
        warnings.append("Drunk driving incidents reported on this route")
        recommendations.append("Extra caution after 10 PM — watch for erratic drivers")
    elif top_cause == "wrong_side":
        warnings.append("Wrong-side driving is a frequent cause of accidents here")
        recommendations.append("Stay alert for oncoming traffic, especially near curves")
    elif top_cause == "red_light_jumping":
        warnings.append("Red light violations common in this area")
        recommendations.append("Approach intersections with caution even on green")
    elif top_cause == "distracted_driving":
        warnings.append("Distracted driving incidents reported")
        recommendations.append("Avoid phone use and maintain focus on the road")

    # Time-specific warnings
    if departure_hour is not None:
        if departure_hour in _NIGHT_HOURS:
            warnings.append("Night travel carries elevated risk on this route")
            recommendations.append("Consider traveling during daylight hours if possible")
            recommendations.append("Ensure headlights are working and use high beam on unlit stretches")
        elif departure_hour in _PEAK_HOURS:
            warnings.append("Rush hour congestion increases accident risk")
            recommendations.append("Allow extra time and maintain safe following distance")

    # Weather warnings
    weather_issues = set()
    for c in clusters:
        if c.common_weather:
            wl = c.common_weather.lower()
            if "rain" in wl:
                weather_issues.add("rain")
            if "fog" in wl:
                weather_issues.add("fog")
    if "rain" in weather_issues:
        warnings.append("Rain-related accidents common on this route")
        recommendations.append("Reduce speed in wet conditions and maintain extra distance")
    if "fog" in weather_issues:
        warnings.append("Fog-related incidents reported")
        recommendations.append("Use fog lights and drive slowly in low visibility")

    # Fatal zones
    if total_fatal > 0:
        warnings.append(f"{total_fatal} fatal accident{'s' if total_fatal > 1 else ''} recorded on this route")

    # Women's safety specific
    if women_safety_mode:
        if departure_hour is not None and departure_hour in _NIGHT_HOURS:
            recommendations.append("Share your live location with a trusted contact")
            recommendations.append("Keep the SOS button readily accessible")
        recommendations.append("Prefer well-lit main roads over shortcuts")

    # General recommendation
    if not recommendations:
        recommendations.append("Drive defensively and follow traffic rules")

    return SafetyBriefing(
        summary=summary,
        warnings=warnings,
        recommendations=recommendations,
        danger_zones=danger_zones,
    )


async def _llm_briefing(
    clusters: list,
    danger_zones: List[DangerZone],
    departure_hour: Optional[int],
    women_safety_mode: bool,
    route_geometry: List[Tuple[float, float]],
) -> SafetyBriefing:
    """Generate a briefing using an LLM API call."""
    # Build structured context for the LLM
    context = {
        "total_danger_zones": len(danger_zones),
        "clusters": [
            {
                "lat": float(c.cluster_lat),
                "lon": float(c.cluster_lon),
                "accidents": c.accident_count,
                "fatal": c.fatal_count,
                "grievous": c.grievous_count,
                "dominant_cause": c.dominant_cause,
                "peak_hour": c.peak_hour,
                "common_weather": c.common_weather,
            }
            for c in clusters[:10]
        ],
        "departure_hour": departure_hour,
        "women_safety_mode": women_safety_mode,
        "route_length_points": len(route_geometry),
    }

    system_prompt = (
        "You are a road safety expert for Indian roads. Given route analysis data, "
        "generate a concise safety briefing. Be specific about causes and times. "
        "Give actionable advice. Be direct, not alarmist. "
        "Output valid JSON matching this exact schema:\n"
        '{"summary": "2-3 sentence overview", '
        '"warnings": ["specific warning 1", ...], '
        '"recommendations": ["actionable tip 1", ...], '
        '"danger_zones": [{"location_description": "near X", "latitude": N, "longitude": N, '
        '"reason": "why dangerous", "severity": "high|moderate|low"}]}'
    )

    user_message = f"Route analysis data:\n{json.dumps(context, indent=2)}"

    if settings.llm_provider == "anthropic":
        return await _call_anthropic(system_prompt, user_message, danger_zones)
    elif settings.llm_provider == "openai":
        return await _call_openai(system_prompt, user_message, danger_zones)
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")


async def _call_anthropic(
    system_prompt: str,
    user_message: str,
    fallback_zones: List[DangerZone],
) -> SafetyBriefing:
    """Call Anthropic Claude API."""
    import httpx

    async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.llm_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": settings.llm_model,
                "max_tokens": 1024,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_message}],
            },
        )
        resp.raise_for_status()
        data = resp.json()

    text_content = data["content"][0]["text"]
    return _parse_llm_response(text_content, fallback_zones)


async def _call_openai(
    system_prompt: str,
    user_message: str,
    fallback_zones: List[DangerZone],
) -> SafetyBriefing:
    """Call OpenAI API."""
    import httpx

    async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.llm_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.llm_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "max_tokens": 1024,
                "temperature": 0.3,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    text_content = data["choices"][0]["message"]["content"]
    return _parse_llm_response(text_content, fallback_zones)


def _parse_llm_response(
    text: str,
    fallback_zones: List[DangerZone],
) -> SafetyBriefing:
    """Parse LLM JSON response into SafetyBriefing, with fallback handling."""
    # Extract JSON from potential markdown code blocks
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    try:
        parsed = json.loads(text.strip())
    except json.JSONDecodeError:
        logger.warning("llm_response_parse_failed", response=text[:200])
        raise

    # Parse danger zones from LLM or use our precomputed ones
    llm_zones = []
    for dz in parsed.get("danger_zones", []):
        try:
            llm_zones.append(DangerZone(**dz))
        except Exception:
            pass

    return SafetyBriefing(
        summary=parsed.get("summary", "Safety briefing could not be generated."),
        warnings=parsed.get("warnings", []),
        recommendations=parsed.get("recommendations", []),
        danger_zones=llm_zones if llm_zones else fallback_zones,
    )
