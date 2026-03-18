"""
SOS Context endpoint — generates an enriched emergency packet
with nearby facilities, known hazards, and a ready-to-share message.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.sos import SOSRequest, SOSContext, NearbyFacility, KnownHazard
from app.services.geocoding import reverse_geocode
from app.core.logging import logger

router = APIRouter(prefix="/sos", tags=["sos"])

# Find the nearest POI of a given type, ordered by distance
_NEAREST_POI_SQL = text(
    """
    SELECT
        poi_type,
        name,
        ST_Distance(
            geom::geography,
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
        ) AS distance_m,
        latitude,
        longitude
    FROM safety_pois
    WHERE poi_type = :poi_type
      AND ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
          5000
      )
    ORDER BY distance_m
    LIMIT 1
    """
)

# Active community reports within 500m
_NEARBY_REPORTS_SQL = text(
    """
    SELECT
        report_type,
        description,
        severity,
        ST_Distance(
            geom::geography,
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
        ) AS distance_m
    FROM community_reports
    WHERE status != 'dismissed'
      AND expires_at > NOW()
      AND ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
          500
      )
    ORDER BY severity DESC
    LIMIT 10
    """
)

# Accident profile within 500m
_ACCIDENT_PROFILE_SQL = text(
    """
    SELECT
        COUNT(*) AS total,
        COUNT(*) FILTER (WHERE severity = 'fatal') AS fatal,
        COUNT(*) FILTER (WHERE severity = 'grievous') AS grievous,
        mode() WITHIN GROUP (ORDER BY cause) AS top_cause
    FROM accidents
    WHERE ST_DWithin(
        geom::geography,
        ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
        500
    )
    """
)


def _build_shareable_message(
    address: str | None,
    lat: float,
    lon: float,
    nearest_police: NearbyFacility | None,
    nearest_hospital: NearbyFacility | None,
    hazard_count: int,
    accident_profile: str,
) -> str:
    maps_url = f"https://maps.google.com/?q={lat},{lon}"
    lines = [f"EMERGENCY - I need help!"]

    if address:
        lines.append(f"Location: {address}")

    lines.append(f"GPS: {maps_url}")

    if nearest_police:
        lines.append(
            f"Nearest police: {nearest_police.name or 'Police Station'} "
            f"({int(nearest_police.distance_m)}m away)"
        )

    if nearest_hospital:
        lines.append(
            f"Nearest hospital: {nearest_hospital.name or 'Hospital'} "
            f"({int(nearest_hospital.distance_m)}m away)"
        )

    if hazard_count > 0:
        lines.append(f"Active safety reports nearby: {hazard_count}")

    if accident_profile:
        lines.append(f"Area risk: {accident_profile}")

    return "\n".join(lines)


def _build_accident_profile(total: int, fatal: int, grievous: int, top_cause: str | None) -> str:
    if total == 0:
        return "No recorded accidents nearby"
    parts = [f"{total} accidents recorded nearby"]
    if fatal > 0:
        parts.append(f"{fatal} fatal")
    if grievous > 0:
        parts.append(f"{grievous} grievous")
    if top_cause:
        parts.append(f"most common cause: {top_cause.replace('_', ' ')}")
    return ", ".join(parts)


@router.post("/context", response_model=SOSContext)
async def get_sos_context(
    payload: SOSRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate an enriched emergency context packet.

    Queries nearest police station and hospital, active community hazard reports,
    and the local accident profile to produce a ready-to-share emergency message.
    Designed to respond in under 500ms using indexed PostGIS spatial queries.
    """
    lat, lon = payload.latitude, payload.longitude
    params = {"lat": lat, "lon": lon}

    # Run all queries in parallel
    import asyncio

    address_task = _safe_reverse_geocode(lat, lon)
    police_task = db.execute(_NEAREST_POI_SQL, {**params, "poi_type": "police_station"})
    hospital_task = db.execute(_NEAREST_POI_SQL, {**params, "poi_type": "hospital"})
    reports_task = db.execute(_NEARBY_REPORTS_SQL, params)
    accidents_task = db.execute(_ACCIDENT_PROFILE_SQL, params)

    address, police_result, hospital_result, reports_result, accidents_result = (
        await asyncio.gather(
            address_task, police_task, hospital_task, reports_task, accidents_task
        )
    )

    # Parse nearest police
    nearest_police = None
    police_row = police_result.fetchone()
    if police_row:
        nearest_police = NearbyFacility(
            poi_type=police_row.poi_type,
            name=police_row.name,
            distance_m=round(police_row.distance_m, 1),
            latitude=police_row.latitude,
            longitude=police_row.longitude,
        )

    # Parse nearest hospital
    nearest_hospital = None
    hospital_row = hospital_result.fetchone()
    if hospital_row:
        nearest_hospital = NearbyFacility(
            poi_type=hospital_row.poi_type,
            name=hospital_row.name,
            distance_m=round(hospital_row.distance_m, 1),
            latitude=hospital_row.latitude,
            longitude=hospital_row.longitude,
        )

    # Parse community hazards
    known_hazards = []
    for row in reports_result.fetchall():
        known_hazards.append(
            KnownHazard(
                hazard_type=row.report_type,
                description=row.description,
                severity=row.severity or 1,
                distance_m=round(row.distance_m, 1),
            )
        )

    # Parse accident profile
    acc_row = accidents_result.fetchone()
    accident_profile = ""
    if acc_row:
        accident_profile = _build_accident_profile(
            total=acc_row.total or 0,
            fatal=acc_row.fatal or 0,
            grievous=acc_row.grievous or 0,
            top_cause=acc_row.top_cause,
        )

    shareable_message = _build_shareable_message(
        address=address,
        lat=lat,
        lon=lon,
        nearest_police=nearest_police,
        nearest_hospital=nearest_hospital,
        hazard_count=len(known_hazards),
        accident_profile=accident_profile,
    )

    logger.info(
        "sos_context_generated",
        lat=lat,
        lon=lon,
        has_police=nearest_police is not None,
        has_hospital=nearest_hospital is not None,
        hazards=len(known_hazards),
    )

    return SOSContext(
        location_description=address,
        nearest_police=nearest_police,
        nearest_hospital=nearest_hospital,
        known_hazards=known_hazards,
        accident_profile=accident_profile,
        shareable_message=shareable_message,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


async def _safe_reverse_geocode(lat: float, lon: float) -> str | None:
    """Reverse geocode with a timeout — never block SOS on a slow geocoding call."""
    import asyncio

    try:
        return await asyncio.wait_for(reverse_geocode(lat, lon), timeout=3.0)
    except Exception:
        return None
