"""
Safety Corridor Finder — locates the nearest safe stretch ahead on a route.

Given a user's GPS position and pre-computed segment risks, scans forward
to find the next low-risk segment with nearby infrastructure.
"""
import math
from typing import List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.corridor import (
    SafetyCorridorResponse,
    SafeStretch,
    IntermediateWarning,
)

_SAFE_THRESHOLD = 0.15  # Below this risk_score = "safe"

_INFRA_SQL = text("""
    SELECT
        (SELECT COUNT(*) FROM safety_pois
         WHERE poi_type = 'police_station'
           AND ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography, 1000)
        ) AS police,
        (SELECT COUNT(*) FROM safety_pois
         WHERE poi_type = 'hospital'
           AND ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography, 2000)
        ) AS hospitals
""")


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _snap_to_segment(lat: float, lon: float, segments: List[dict]) -> int:
    """Find the segment index whose midpoint is closest to the GPS position."""
    best_idx = 0
    best_dist = float("inf")
    for i, seg in enumerate(segments):
        mid_lat = (seg["start"][0] + seg["end"][0]) / 2
        mid_lon = (seg["start"][1] + seg["end"][1]) / 2
        dist = (lat - mid_lat) ** 2 + (lon - mid_lon) ** 2
        if dist < best_dist:
            best_dist = dist
            best_idx = i
    return best_idx


async def find_safety_corridor(
    db: AsyncSession,
    latitude: float,
    longitude: float,
    segment_risks: List[dict],
) -> SafetyCorridorResponse:
    """Find the nearest safe stretch ahead on the route."""
    if not segment_risks:
        return SafetyCorridorResponse(
            current_segment_index=0,
            current_risk_score=0.0,
            current_risk_factor=None,
            distance_to_safety_km=0.0,
            estimated_minutes=0.0,
            intermediate_warnings=[],
            is_currently_safe=True,
            message="No segment data available.",
        )

    # Snap GPS to nearest segment
    current_idx = _snap_to_segment(latitude, longitude, segment_risks)
    current_seg = segment_risks[current_idx]
    current_risk = current_seg.get("risk_score", 0.0)
    current_factor = current_seg.get("top_risk_factor")

    # Check if already safe
    if current_risk < _SAFE_THRESHOLD:
        return SafetyCorridorResponse(
            current_segment_index=current_idx,
            current_risk_score=round(current_risk, 3),
            current_risk_factor=current_factor,
            distance_to_safety_km=0.0,
            estimated_minutes=0.0,
            intermediate_warnings=[],
            is_currently_safe=True,
            message="You are currently on a safe stretch of road.",
        )

    # Scan forward for next safe segment
    distance_km = 0.0
    intermediate_warnings: List[IntermediateWarning] = []
    safe_stretch: Optional[SafeStretch] = None

    for i in range(current_idx + 1, len(segment_risks)):
        seg = segment_risks[i]
        prev = segment_risks[i - 1]
        # Accumulate distance
        seg_dist = _haversine_km(
            prev["end"][0], prev["end"][1],
            seg["start"][0], seg["start"][1],
        ) + _haversine_km(
            seg["start"][0], seg["start"][1],
            seg["end"][0], seg["end"][1],
        )
        distance_km += seg_dist

        seg_risk = seg.get("risk_score", 0.0)

        if seg_risk >= 0.3:
            intermediate_warnings.append(IntermediateWarning(
                risk_score=round(seg_risk, 3),
                top_risk_factor=seg.get("top_risk_factor"),
                distance_from_current_km=round(distance_km, 2),
            ))

        if seg_risk < _SAFE_THRESHOLD:
            # Found a safe segment — check infrastructure
            mid_lat = (seg["start"][0] + seg["end"][0]) / 2
            mid_lon = (seg["start"][1] + seg["end"][1]) / 2

            infra_result = await db.execute(_INFRA_SQL, {"lat": mid_lat, "lon": mid_lon})
            infra_row = infra_result.fetchone()
            police = infra_row.police if infra_row else 0
            hospitals = infra_row.hospitals if infra_row else 0

            reason_parts = ["Low accident history"]
            if police > 0:
                reason_parts.append(f"police station within 1 km")
            if hospitals > 0:
                reason_parts.append(f"hospital within 2 km")

            safe_stretch = SafeStretch(
                start=tuple(seg["start"]),
                end=tuple(seg["end"]),
                risk_score=round(seg_risk, 3),
                police_nearby=police,
                hospitals_nearby=hospitals,
                reason=", ".join(reason_parts),
            )
            break

    est_minutes = round(distance_km / 40 * 60, 1) if distance_km > 0 else 0.0

    if safe_stretch:
        message = (
            f"You are on a high-risk segment ({_format_factor(current_factor)}). "
            f"The nearest safe stretch is {distance_km:.1f} km ahead "
            f"(~{est_minutes:.0f} min). {safe_stretch.reason}."
        )
    else:
        message = (
            f"You are on a high-risk segment ({_format_factor(current_factor)}). "
            f"No clearly safe stretch found ahead on this route. "
            "Exercise heightened caution and consider stopping at the next facility."
        )

    return SafetyCorridorResponse(
        current_segment_index=current_idx,
        current_risk_score=round(current_risk, 3),
        current_risk_factor=current_factor,
        safe_stretch=safe_stretch,
        distance_to_safety_km=round(distance_km, 2),
        estimated_minutes=est_minutes,
        intermediate_warnings=intermediate_warnings[:5],
        is_currently_safe=False,
        message=message,
    )


def _format_factor(factor: Optional[str]) -> str:
    if not factor:
        return "elevated risk"
    return factor.replace("_", " ")
