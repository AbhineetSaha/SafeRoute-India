"""
Risk Profile service — builds a cause-based risk breakdown from accident rows.

Zero extra DB queries: operates on the accident rows already fetched by score_route().
"""
from typing import Dict, List, Any, Optional


# Causes that a driver can mitigate through behavior
_CONTROLLABLE_CAUSES = {
    "over_speeding", "drunk_driving", "distracted_driving",
    "red_light_jumping", "use_of_mobile_phone", "not_wearing_helmet",
    "not_wearing_seatbelt", "lane_violation",
}

# Environmental / infrastructure causes — harder for a single driver to avoid
_ENVIRONMENTAL_CAUSES = {
    "poor_road_condition", "fog", "rain", "poor_visibility",
    "pothole", "no_street_lights", "missing_signage",
}


def build_risk_profile(rows: list) -> Optional[Dict[str, Any]]:
    """
    Build a risk profile from accident rows already in memory.

    Returns:
    {
        "cause_breakdown": [{"cause": str, "count": int, "percentage": float}, ...],
        "weather_breakdown": [{"condition": str, "count": int, "percentage": float}, ...],
        "controllability": float,  # 0.0 = all environmental, 1.0 = all driver-controllable
        "controllability_label": "high" | "moderate" | "low",
        "top_causes": [{"cause": str, "percentage": float, "is_controllable": bool}, ...],
    }
    """
    if not rows:
        return None

    total = len(rows)

    # Cause aggregation
    cause_counts: Dict[str, int] = {}
    weather_counts: Dict[str, int] = {}
    controllable_count = 0
    environmental_count = 0

    for row in rows:
        cause = row.cause if hasattr(row, "cause") and row.cause else "unknown"
        cause_counts[cause] = cause_counts.get(cause, 0) + 1

        if cause in _CONTROLLABLE_CAUSES:
            controllable_count += 1
        elif cause in _ENVIRONMENTAL_CAUSES:
            environmental_count += 1

        weather = None
        if hasattr(row, "weather_condition"):
            weather = row.weather_condition
        if weather:
            weather_counts[weather] = weather_counts.get(weather, 0) + 1

    # Sort causes by count descending
    sorted_causes = sorted(cause_counts.items(), key=lambda x: x[1], reverse=True)
    cause_breakdown = [
        {
            "cause": _format_cause(cause),
            "count": count,
            "percentage": round(count / total * 100, 1),
        }
        for cause, count in sorted_causes
        if cause != "unknown"
    ]

    # Weather breakdown
    sorted_weather = sorted(weather_counts.items(), key=lambda x: x[1], reverse=True)
    weather_breakdown = [
        {
            "condition": cond.replace("_", " ").title(),
            "count": count,
            "percentage": round(count / total * 100, 1),
        }
        for cond, count in sorted_weather
    ]

    # Controllability score
    classified = controllable_count + environmental_count
    if classified > 0:
        controllability = round(controllable_count / classified, 2)
    else:
        controllability = 0.5  # unknown causes → neutral

    if controllability >= 0.6:
        controllability_label = "high"
    elif controllability >= 0.3:
        controllability_label = "moderate"
    else:
        controllability_label = "low"

    # Top causes (max 5)
    top_causes = []
    for cause_raw, count in sorted_causes[:5]:
        if cause_raw == "unknown":
            continue
        top_causes.append({
            "cause": _format_cause(cause_raw),
            "percentage": round(count / total * 100, 1),
            "is_controllable": cause_raw in _CONTROLLABLE_CAUSES,
        })

    return {
        "cause_breakdown": cause_breakdown,
        "weather_breakdown": weather_breakdown,
        "controllability": controllability,
        "controllability_label": controllability_label,
        "top_causes": top_causes,
    }


def _format_cause(cause: str) -> str:
    return cause.replace("_", " ").title()
