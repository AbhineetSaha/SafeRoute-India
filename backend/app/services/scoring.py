"""
Route safety scoring engine.

Algorithm:
1. For each route's polyline, query PostGIS for accidents within `buffer_meters`.
2. Compute weighted accident score using:
   - Severity weight  (fatal > grievous > minor > damage_only)
   - Recency weight   (exponential decay over 3 years)
   - Time-of-day weight (if departure_hour provided)
   - Road type baseline (NH/expressway are relatively safer per km)
3. Normalise by route length (accidents per km).
4. Map to 0–100 score via exponential decay function.
"""
import math
from datetime import date, datetime
from typing import List, Dict, Any, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import logger
from app.schemas.route import RiskLevel, AccidentSummary, WomenSafetyFactors, LightingScore, SegmentRisk
from app.services.risk_profile import build_risk_profile

settings = get_settings()

# ---------------------------------------------------------------------------
# Severity weights (relative risk contribution)
# ---------------------------------------------------------------------------
SEVERITY_WEIGHTS: Dict[str, float] = {
    "fatal": 10.0,
    "grievous": 4.0,
    "minor": 1.5,
    "damage_only": 0.5,
    "unknown": 1.0,
}

# Hours with elevated accident risk (0-indexed). Peak = 1.5×, off-peak = 1.0×
_PEAK_HOURS = {18, 19, 20, 21, 7, 8}       # evening rush + morning rush
_NIGHT_HOURS = {22, 23, 0, 1, 2, 3, 4}     # late night (drunk driving spike)


def _time_weight(hour: Optional[int]) -> float:
    if hour is None:
        return 1.0
    if hour in _PEAK_HOURS:
        return 1.4
    if hour in _NIGHT_HOURS:
        return 1.6
    return 1.0


def _recency_weight(accident_date: Optional[date]) -> float:
    """Exponential decay: accidents from today = 1.0, from 3 years ago ≈ 0.05."""
    if accident_date is None:
        return 0.5  # unknown date — moderate weight
    days_old = (date.today() - accident_date).days
    return math.exp(-days_old / settings.scoring_decay_days)


def _score_from_density(density: float) -> int:
    """
    Map accidents-per-km (weighted) to a 0–100 safety score.
    density = 0   → score 100 (perfectly safe)
    density = 1   → score ~72
    density = 3   → score ~37
    density = 10+ → score <10
    """
    raw = 100.0 * math.exp(-density / 3.0)
    return max(0, min(100, round(raw)))


def _risk_level(score: int) -> RiskLevel:
    if score >= 75:
        return RiskLevel.low
    if score >= 50:
        return RiskLevel.moderate
    if score >= 25:
        return RiskLevel.high
    return RiskLevel.very_high


# ---------------------------------------------------------------------------
# PostGIS query
# ---------------------------------------------------------------------------

_ACCIDENTS_ALONG_ROUTE_SQL = text(
    """
    SELECT
        a.id,
        a.latitude,
        a.longitude,
        a.accident_date,
        a.accident_hour,
        a.severity,
        a.fatalities,
        a.injuries,
        a.cause
    FROM accidents a
    WHERE ST_DWithin(
        a.geom::geography,
        ST_SetSRID(
            ST_GeomFromText(:route_wkt),
            4326
        )::geography,
        :buffer_meters
    )
    ORDER BY a.accident_date DESC NULLS LAST
    LIMIT 5000
    """
)


def _build_linestring_wkt(coords: List[Tuple[float, float]]) -> str:
    """Convert list of (lat, lon) to WKT LINESTRING."""
    pairs = ", ".join(f"{lon} {lat}" for lat, lon in coords)
    return f"LINESTRING({pairs})"


async def score_route(
    db: AsyncSession,
    coords: List[Tuple[float, float]],
    departure_hour: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Returns scoring dict:
    {
        safety_score: int,
        risk_level: RiskLevel,
        accident_count_nearby: int,
        accident_summary: AccidentSummary,
    }
    """
    if len(coords) < 2:
        return _empty_score()

    wkt = _build_linestring_wkt(coords)

    result = await db.execute(
        _ACCIDENTS_ALONG_ROUTE_SQL,
        {
            "route_wkt": wkt,
            "buffer_meters": settings.accident_buffer_meters,
        },
    )
    rows = result.fetchall()

    if not rows:
        return {
            "safety_score": 95,
            "risk_level": RiskLevel.low,
            "accident_count_nearby": 0,
            "accident_summary": AccidentSummary(
                total_accidents=0,
                fatal_count=0,
                grievous_count=0,
                minor_count=0,
                most_common_cause=None,
                peak_hour=None,
            ),
        }

    # Compute route length for normalisation
    from app.services.routing import polyline_length_km
    length_km = polyline_length_km(coords)
    if length_km < 0.1:
        length_km = 0.1

    time_w = _time_weight(departure_hour)

    total_weighted = 0.0
    severity_counts: Dict[str, int] = {}
    cause_counts: Dict[str, int] = {}
    hour_counts: Dict[int, int] = {}
    fatal = grievous = minor = 0

    for row in rows:
        sev = str(row.severity) if row.severity else "unknown"
        sw = SEVERITY_WEIGHTS.get(sev, 1.0)
        rw = _recency_weight(row.accident_date)
        total_weighted += sw * rw * time_w

        severity_counts[sev] = severity_counts.get(sev, 0) + 1

        if sev == "fatal":
            fatal += 1
        elif sev == "grievous":
            grievous += 1
        elif sev == "minor":
            minor += 1

        if row.cause:
            cause_counts[row.cause] = cause_counts.get(row.cause, 0) + 1
        if row.accident_hour is not None:
            hour_counts[row.accident_hour] = hour_counts.get(row.accident_hour, 0) + 1

    density = total_weighted / length_km
    score = _score_from_density(density)

    most_common_cause = max(cause_counts, key=cause_counts.get) if cause_counts else None
    peak_hour = max(hour_counts, key=hour_counts.get) if hour_counts else None

    logger.debug(
        "route_scored",
        accidents=len(rows),
        length_km=round(length_km, 2),
        density=round(density, 4),
        score=score,
    )

    # Attempt ML-based segment risk prediction
    segment_risks = await _predict_segment_risks(db, coords, rows, departure_hour)

    # Build risk profile (pure aggregation, no DB queries)
    risk_profile = build_risk_profile(rows)

    return {
        "safety_score": score,
        "risk_level": _risk_level(score),
        "accident_count_nearby": len(rows),
        "accident_summary": AccidentSummary(
            total_accidents=len(rows),
            fatal_count=fatal,
            grievous_count=grievous,
            minor_count=minor,
            most_common_cause=most_common_cause,
            peak_hour=peak_hour,
        ),
        "segment_risks": segment_risks,
        "risk_profile": risk_profile,
    }


def _empty_score() -> Dict[str, Any]:
    return {
        "safety_score": 50,
        "risk_level": RiskLevel.moderate,
        "accident_count_nearby": 0,
        "accident_summary": AccidentSummary(
            total_accidents=0,
            fatal_count=0,
            grievous_count=0,
            minor_count=0,
            most_common_cause=None,
            peak_hour=None,
        ),
    }


# ---------------------------------------------------------------------------
# Women's Safety Mode scoring
# ---------------------------------------------------------------------------

_COMMUNITY_REPORTS_SQL = text(
    """
    SELECT severity
    FROM community_reports
    WHERE status != 'dismissed'
      AND expires_at > NOW()
      AND ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_GeomFromText(:route_wkt), 4326)::geography,
          200
      )
    """
)

_POLICE_STATIONS_SQL = text(
    """
    SELECT COUNT(*) AS cnt
    FROM safety_pois
    WHERE poi_type = 'police_station'
      AND ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_GeomFromText(:route_wkt), 4326)::geography,
          1000
      )
    """
)

_HOSPITALS_SQL = text(
    """
    SELECT COUNT(*) AS cnt
    FROM safety_pois
    WHERE poi_type = 'hospital'
      AND ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_GeomFromText(:route_wkt), 4326)::geography,
          2000
      )
    """
)


def _women_time_multiplier(hour: Optional[int]) -> float:
    """Enhanced time-of-day multiplier for women's safety."""
    if hour is None:
        return 1.0
    if hour >= 22 or hour < 4:   # night
        return 2.0
    if 20 <= hour < 22:          # late evening
        return 1.7
    if 4 <= hour < 6:            # early morning
        return 1.5
    return 1.0


async def score_route_women_safety(
    db: AsyncSession,
    coords: List[Tuple[float, float]],
    departure_hour: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Women's Safety Mode scoring.

    Layers on top of the base accident score:
    - Infrastructure bonus from nearby police stations and hospitals
    - Community report penalty from active user reports
    - Enhanced time-of-day weighting for night / late evening / early morning
    """
    # 1. Get base score from existing scoring
    base_result = await score_route(db, coords, departure_hour)
    base_score = base_result["safety_score"]

    if len(coords) < 2:
        base_result["base_safety_score"] = base_score
        base_result["women_safety_factors"] = WomenSafetyFactors(
            police_stations_nearby=0,
            hospitals_nearby=0,
            community_reports_nearby=0,
            lighting_score=LightingScore.unknown,
        )
        return base_result

    # 2. Build route WKT
    wkt = _build_linestring_wkt(coords)

    # 3. Query community reports within 200m
    reports_result = await db.execute(_COMMUNITY_REPORTS_SQL, {"route_wkt": wkt})
    report_rows = reports_result.fetchall()
    community_reports_nearby = len(report_rows)
    severity_penalty_sum = sum(
        (row.severity if row.severity else 1) * 2 for row in report_rows
    )

    # 4. Query police stations within 1000m
    police_result = await db.execute(_POLICE_STATIONS_SQL, {"route_wkt": wkt})
    police_count = police_result.scalar() or 0

    # 5. Query hospitals within 2000m
    hospital_result = await db.execute(_HOSPITALS_SQL, {"route_wkt": wkt})
    hospital_count = hospital_result.scalar() or 0

    # 6. Infrastructure bonus
    infra_bonus = 0
    if police_count >= 3:
        infra_bonus += 5
    if hospital_count >= 2:
        infra_bonus += 3

    # 7. Community penalty (capped at -30)
    community_penalty = max(-30, -severity_penalty_sum)

    # 8. Enhanced time multiplier for women's safety
    time_mult = _women_time_multiplier(departure_hour)
    community_penalty = int(community_penalty * time_mult)
    community_penalty = max(-30, community_penalty)  # re-cap after multiplication

    # 9. Final score
    final_score = max(0, min(100, base_score + infra_bonus + community_penalty))

    logger.debug(
        "women_safety_scored",
        base_score=base_score,
        infra_bonus=infra_bonus,
        community_penalty=community_penalty,
        time_mult=time_mult,
        final_score=final_score,
        police=police_count,
        hospitals=hospital_count,
        reports=community_reports_nearby,
    )

    return {
        "safety_score": final_score,
        "base_safety_score": base_score,
        "risk_level": _risk_level(final_score),
        "accident_count_nearby": base_result["accident_count_nearby"],
        "accident_summary": base_result["accident_summary"],
        "segment_risks": base_result.get("segment_risks"),
        "women_safety_factors": WomenSafetyFactors(
            police_stations_nearby=police_count,
            hospitals_nearby=hospital_count,
            community_reports_nearby=community_reports_nearby,
            lighting_score=LightingScore.unknown,
        ),
    }


# ---------------------------------------------------------------------------
# ML-based segment risk prediction
# ---------------------------------------------------------------------------

_SEGMENT_ACCIDENTS_SQL = text(
    """
    SELECT
        a.latitude,
        a.longitude,
        a.severity,
        a.accident_date,
        a.cause,
        a.weather_condition,
        a.junction_type,
        a.accident_hour,
        EXTRACT(DOW FROM a.accident_date)::int AS day_of_week,
        (CURRENT_DATE - a.accident_date::date) AS days_old
    FROM accidents a
    WHERE ST_DWithin(
        a.geom::geography,
        ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
        300
    )
    AND a.accident_date >= CURRENT_DATE - INTERVAL '3 years'
    LIMIT 500
    """
)

_SEGMENT_POLICE_SQL = text(
    """
    SELECT COUNT(*) FROM safety_pois
    WHERE poi_type = 'police_station'
      AND ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
          1000
      )
    """
)

_SEGMENT_HOSPITAL_SQL = text(
    """
    SELECT COUNT(*) FROM safety_pois
    WHERE poi_type = 'hospital'
      AND ST_DWithin(
          geom::geography,
          ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
          2000
      )
    """
)


def _segment_route(
    coords: List[Tuple[float, float]],
    segment_length_deg: float = 0.005,
) -> List[Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]]:
    """
    Break a route polyline into ~500m segments.
    Returns: [(start, end, midpoint), ...]
    """
    segments = []
    accumulated = 0.0

    seg_start = coords[0]
    for i in range(1, len(coords)):
        prev = coords[i - 1]
        curr = coords[i]
        # Approximate distance in degrees
        dlat = curr[0] - prev[0]
        dlon = curr[1] - prev[1]
        dist = math.sqrt(dlat ** 2 + dlon ** 2)
        accumulated += dist

        if accumulated >= segment_length_deg:
            midlat = (seg_start[0] + curr[0]) / 2
            midlon = (seg_start[1] + curr[1]) / 2
            segments.append((seg_start, curr, (midlat, midlon)))
            seg_start = curr
            accumulated = 0.0

    # Final segment
    if seg_start != coords[-1]:
        midlat = (seg_start[0] + coords[-1][0]) / 2
        midlon = (seg_start[1] + coords[-1][1]) / 2
        segments.append((seg_start, coords[-1], (midlat, midlon)))

    return segments


def _determine_top_risk_factor(accidents: list) -> Optional[str]:
    """Determine the top risk factor from a list of accident dicts."""
    if not accidents:
        return None

    fatal_count = sum(1 for a in accidents if a.get("severity") == "fatal")
    if fatal_count > 0:
        return "fatal_history"

    cause_counts: Dict[str, int] = {}
    for a in accidents:
        c = a.get("cause", "")
        if c:
            cause_counts[c] = cause_counts.get(c, 0) + 1

    if cause_counts:
        top_cause = max(cause_counts, key=cause_counts.get)
        return top_cause.replace("_", " ")

    return "accident_history"


async def _predict_segment_risks(
    db: AsyncSession,
    coords: List[Tuple[float, float]],
    route_accidents: list,
    departure_hour: Optional[int] = None,
) -> Optional[List[SegmentRisk]]:
    """
    Predict per-segment risk scores using the ML model.
    Falls back to a heuristic if the model is not available.
    """
    segments = _segment_route(coords)
    if not segments:
        return None

    # Try to get the ML model from app state
    model = None
    try:
        from starlette.requests import Request
        # Model is loaded in app.state at startup; access via import
        # Since we don't have request context here, try importing the app
        from app.main import app
        model = getattr(app.state, "risk_model", None)
    except Exception:
        pass

    # Group route accidents by nearest segment for heuristic fallback
    from ml.features import snap_to_grid, extract_features_from_cell_data, FEATURE_NAMES

    segment_results: List[SegmentRisk] = []

    for start, end, midpoint in segments:
        mid_lat, mid_lon = midpoint

        # Find accidents near this segment's midpoint
        nearby = []
        for row in route_accidents:
            dlat = row.latitude - mid_lat
            dlon = row.longitude - mid_lon
            if abs(dlat) < 0.005 and abs(dlon) < 0.005:
                nearby.append({
                    "severity": str(row.severity) if row.severity else "unknown",
                    "cause": row.cause,
                    "accident_hour": row.accident_hour,
                    "days_old": (date.today() - row.accident_date).days if row.accident_date else 365,
                })

        if model is not None:
            # ML prediction
            try:
                import numpy as np
                features = extract_features_from_cell_data(
                    accidents=nearby,
                    query_hour=departure_hour,
                )
                raw_risk = float(model.predict(features.reshape(1, -1))[0])
                # Normalize to 0-1 range using sigmoid-like function
                risk_score = min(1.0, max(0.0, 1.0 - math.exp(-raw_risk / 5.0)))
            except Exception as e:
                logger.warning("ml_segment_prediction_failed", error=str(e))
                risk_score = _heuristic_segment_risk(nearby, departure_hour)
        else:
            # Heuristic fallback
            risk_score = _heuristic_segment_risk(nearby, departure_hour)

        segment_results.append(SegmentRisk(
            start=start,
            end=end,
            risk_score=round(risk_score, 3),
            top_risk_factor=_determine_top_risk_factor(nearby),
        ))

    return segment_results if segment_results else None


def _heuristic_segment_risk(
    accidents: list,
    departure_hour: Optional[int] = None,
) -> float:
    """Simple heuristic risk score (0-1) when ML model is unavailable."""
    if not accidents:
        return 0.05

    weighted = 0.0
    for acc in accidents:
        sev = acc.get("severity", "unknown")
        sw = SEVERITY_WEIGHTS.get(sev, 1.0)
        days_old = acc.get("days_old", 365)
        rw = math.exp(-days_old / settings.scoring_decay_days)
        tw = _time_weight(departure_hour)
        weighted += sw * rw * tw

    # Map to 0-1 using the same exponential decay idea
    risk = 1.0 - math.exp(-weighted / 5.0)
    return min(1.0, max(0.0, risk))
