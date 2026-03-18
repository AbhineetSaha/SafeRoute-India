"""
Departure Time Optimizer — computes safety scores for every hour of the day.

Fetches accident data once, then re-scores with different time weights for each hour.
Zero additional DB queries per hour iteration.
"""
import math
from typing import List, Dict, Any, Optional, Tuple
from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.scoring import (
    _ACCIDENTS_ALONG_ROUTE_SQL,
    _build_linestring_wkt,
    SEVERITY_WEIGHTS,
    _time_weight,
    _recency_weight,
    _score_from_density,
    _risk_level,
)
from app.schemas.departure import HourlyScore, OptimalDepartureResponse

settings = get_settings()

_HOUR_LABELS = [
    "12:00 AM", "1:00 AM", "2:00 AM", "3:00 AM", "4:00 AM", "5:00 AM",
    "6:00 AM", "7:00 AM", "8:00 AM", "9:00 AM", "10:00 AM", "11:00 AM",
    "12:00 PM", "1:00 PM", "2:00 PM", "3:00 PM", "4:00 PM", "5:00 PM",
    "6:00 PM", "7:00 PM", "8:00 PM", "9:00 PM", "10:00 PM", "11:00 PM",
]


async def compute_optimal_departure(
    db: AsyncSession,
    coords: List[Tuple[float, float]],
    route_distance_km: float,
    route_duration_minutes: float,
    window_start: Optional[int] = None,
    window_end: Optional[int] = None,
) -> OptimalDepartureResponse:
    """Compute safety scores for all 24 hours (or a time window)."""
    wkt = _build_linestring_wkt(coords)

    # Single DB query — fetch all accidents along the route
    result = await db.execute(
        _ACCIDENTS_ALONG_ROUTE_SQL,
        {"route_wkt": wkt, "buffer_meters": settings.accident_buffer_meters},
    )
    rows = result.fetchall()

    # Pre-compute severity and recency weights (constant across hours)
    row_weights = []
    for row in rows:
        sev = str(row.severity) if row.severity else "unknown"
        sw = SEVERITY_WEIGHTS.get(sev, 1.0)
        rw = _recency_weight(row.accident_date)
        row_weights.append(sw * rw)

    length_km = max(route_distance_km, 0.1)

    # Determine hour range
    hours = list(range(24))
    if window_start is not None and window_end is not None:
        if window_start <= window_end:
            hours = list(range(window_start, window_end + 1))
        else:
            # Wrap around midnight, e.g. 22 to 4
            hours = list(range(window_start, 24)) + list(range(0, window_end + 1))

    # Score each hour
    hourly_scores: List[HourlyScore] = []
    for hour in hours:
        tw = _time_weight(hour)
        total = sum(w * tw for w in row_weights)
        density = total / length_km
        score = _score_from_density(density)
        hourly_scores.append(HourlyScore(
            hour=hour,
            safety_score=score,
            risk_level=_risk_level(score).value,
            label=_HOUR_LABELS[hour],
        ))

    # Find safest and worst
    safest = max(hourly_scores, key=lambda h: h.safety_score)
    worst = min(hourly_scores, key=lambda h: h.safety_score)

    return OptimalDepartureResponse(
        hourly_scores=hourly_scores,
        safest_hour=safest.hour,
        safest_score=safest.safety_score,
        worst_hour=worst.hour,
        worst_score=worst.safety_score,
        score_delta=safest.safety_score - worst.safety_score,
        route_distance_km=round(route_distance_km, 2),
        route_duration_minutes=round(route_duration_minutes, 1),
    )
