"""
Shared feature extraction for the predictive risk model.
Used by both the training pipeline and online inference.

Each 500m grid cell (~0.005 degrees) gets a feature vector built from:
- Historical accident counts by severity
- Cause distribution
- Time-of-day and day-of-week patterns
- Weather condition distribution
- Junction type frequency
- Nearby infrastructure (police stations, hospitals)
- Community report density
"""
import numpy as np
from typing import Dict, Any, List, Optional

# Grid resolution: ~500m at Indian latitudes
GRID_RESOLUTION = 0.005

# Feature names (order matters — must match training)
FEATURE_NAMES = [
    "fatal_count",
    "grievous_count",
    "minor_count",
    "damage_only_count",
    "total_accidents",
    "avg_recency_days",
    "cause_over_speeding",
    "cause_drunk_driving",
    "cause_wrong_side",
    "cause_red_light_jumping",
    "cause_distracted_driving",
    "cause_other",
    "peak_hour_ratio",       # fraction of accidents in peak hours (18-21, 7-9)
    "night_hour_ratio",      # fraction in night hours (22-4)
    "weekend_ratio",         # fraction on weekends
    "weather_rain_ratio",
    "weather_fog_ratio",
    "junction_count",        # accidents at junctions
    "police_stations_1km",
    "hospitals_2km",
    "community_report_count",
    "community_severity_sum",
    "query_hour",            # departure hour (if provided, else -1)
    "query_is_night",        # 1 if query hour is night
]

_PEAK_HOURS = {7, 8, 18, 19, 20, 21}
_NIGHT_HOURS = {22, 23, 0, 1, 2, 3, 4}


def extract_features_from_cell_data(
    accidents: List[Dict[str, Any]],
    police_count: int = 0,
    hospital_count: int = 0,
    community_reports: List[Dict[str, Any]] | None = None,
    query_hour: int | None = None,
) -> np.ndarray:
    """
    Build a feature vector for a single grid cell from raw query results.

    Args:
        accidents: List of dicts with keys: severity, accident_date, cause,
                   weather_condition, junction_type, accident_hour, day_of_week, days_old
        police_count: Number of police stations within 1km
        hospital_count: Number of hospitals within 2km
        community_reports: List of dicts with keys: severity
        query_hour: Departure hour (0-23) or None

    Returns:
        numpy array of shape (len(FEATURE_NAMES),)
    """
    community_reports = community_reports or []

    fatal = grievous = minor = damage_only = 0
    cause_counts: Dict[str, int] = {}
    peak_count = night_count = weekend_count = 0
    rain_count = fog_count = junction_count = 0
    recency_sum = 0.0

    for acc in accidents:
        sev = acc.get("severity", "unknown")
        if sev == "fatal":
            fatal += 1
        elif sev == "grievous":
            grievous += 1
        elif sev == "minor":
            minor += 1
        elif sev == "damage_only":
            damage_only += 1

        cause = acc.get("cause", "other") or "other"
        cause_counts[cause] = cause_counts.get(cause, 0) + 1

        hour = acc.get("accident_hour")
        if hour is not None:
            if hour in _PEAK_HOURS:
                peak_count += 1
            if hour in _NIGHT_HOURS:
                night_count += 1

        dow = acc.get("day_of_week")
        if dow is not None and dow in (5, 6):  # Saturday, Sunday
            weekend_count += 1

        weather = acc.get("weather_condition", "")
        if weather:
            wl = weather.lower()
            if "rain" in wl:
                rain_count += 1
            if "fog" in wl:
                fog_count += 1

        if acc.get("junction_type") and acc["junction_type"] != "none":
            junction_count += 1

        recency_sum += acc.get("days_old", 365)

    total = fatal + grievous + minor + damage_only
    total = max(total, 1)  # avoid division by zero

    avg_recency = recency_sum / total if total > 0 else 365.0

    community_count = len(community_reports)
    community_sev_sum = sum(r.get("severity", 1) for r in community_reports)

    features = np.array([
        fatal,
        grievous,
        minor,
        damage_only,
        total,
        avg_recency,
        cause_counts.get("over_speeding", 0) / total,
        cause_counts.get("drunk_driving", 0) / total,
        cause_counts.get("wrong_side", 0) / total,
        cause_counts.get("red_light_jumping", 0) / total,
        cause_counts.get("distracted_driving", 0) / total,
        sum(v for k, v in cause_counts.items()
            if k not in ("over_speeding", "drunk_driving", "wrong_side",
                         "red_light_jumping", "distracted_driving")) / total,
        peak_count / total,
        night_count / total,
        weekend_count / total,
        rain_count / total,
        fog_count / total,
        junction_count,
        police_count,
        hospital_count,
        community_count,
        community_sev_sum,
        query_hour if query_hour is not None else -1,
        1.0 if query_hour is not None and query_hour in _NIGHT_HOURS else 0.0,
    ], dtype=np.float32)

    return features


def snap_to_grid(lat: float, lon: float) -> tuple[float, float]:
    """Snap a coordinate to the nearest grid cell center."""
    grid_lat = round(lat / GRID_RESOLUTION) * GRID_RESOLUTION
    grid_lon = round(lon / GRID_RESOLUTION) * GRID_RESOLUTION
    return (round(grid_lat, 4), round(grid_lon, 4))
