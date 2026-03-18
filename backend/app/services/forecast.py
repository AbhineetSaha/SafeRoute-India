"""
Daily Risk Forecast — ambient road safety awareness based on historical patterns.

Analyzes accident patterns for today's day-of-week and month across the full dataset
to produce a "road safety weather forecast."
"""
import calendar
from datetime import date, datetime
from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.forecast import RiskForecast, HourlyRisk, CauseAlert

_HOUR_LABELS = [
    "12:00 AM", "1:00 AM", "2:00 AM", "3:00 AM", "4:00 AM", "5:00 AM",
    "6:00 AM", "7:00 AM", "8:00 AM", "9:00 AM", "10:00 AM", "11:00 AM",
    "12:00 PM", "1:00 PM", "2:00 PM", "3:00 PM", "4:00 PM", "5:00 PM",
    "6:00 PM", "7:00 PM", "8:00 PM", "9:00 PM", "10:00 PM", "11:00 PM",
]

# Hourly risk for days matching today's DOW + month
_FORECAST_SQL = text("""
    SELECT
        a.accident_hour AS hour,
        COUNT(*) AS cnt,
        COUNT(*) FILTER (WHERE a.severity = 'fatal') AS fatal_cnt,
        mode() WITHIN GROUP (ORDER BY a.cause) AS top_cause
    FROM accidents a
    WHERE EXTRACT(DOW FROM a.accident_date) = :dow
      AND EXTRACT(MONTH FROM a.accident_date) = :month
      AND a.accident_hour IS NOT NULL
    GROUP BY a.accident_hour
    ORDER BY a.accident_hour
""")

# Overall daily average (for comparison)
_DAILY_AVG_SQL = text("""
    SELECT
        COUNT(*)::float / GREATEST(
            EXTRACT(DAY FROM (MAX(accident_date) - MIN(accident_date))),
            1
        ) AS daily_avg
    FROM accidents
""")

# Top causes for today's DOW
_CAUSES_SQL = text("""
    SELECT
        a.cause,
        COUNT(*) AS cnt,
        mode() WITHIN GROUP (ORDER BY a.accident_hour) AS peak_hour
    FROM accidents a
    WHERE EXTRACT(DOW FROM a.accident_date) = :dow
      AND EXTRACT(MONTH FROM a.accident_date) = :month
      AND a.cause IS NOT NULL
    GROUP BY a.cause
    ORDER BY cnt DESC
    LIMIT 5
""")

_CAUSE_WARNINGS = {
    "over_speeding": "Speed-related accidents are common today — maintain safe speeds",
    "drunk_driving": "Drunk driving incidents peak after 10 PM — stay extra alert at night",
    "wrong_side": "Wrong-side driving risk is elevated — watch for oncoming traffic",
    "distracted_driving": "Distracted driving is a top cause today — avoid phone use",
    "red_light_jumping": "Signal violations are common on days like this — approach intersections cautiously",
    "dangerous_overtaking": "Risky overtaking is common today — maintain safe following distance",
    "brake_failure": "Mechanical failures reported on similar days — check brakes before long trips",
}


async def compute_forecast(
    db: AsyncSession,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> RiskForecast:
    """Compute today's risk forecast based on historical patterns."""
    today = date.today()
    dow = today.weekday()  # 0=Monday ... 6=Sunday
    # PostgreSQL EXTRACT(DOW) uses 0=Sunday, 1=Monday...
    pg_dow = (dow + 1) % 7
    month = today.month
    day_name = calendar.day_name[dow]
    month_name = calendar.month_name[month]

    # Fetch hourly distribution for similar days
    result = await db.execute(_FORECAST_SQL, {"dow": pg_dow, "month": month})
    hourly_rows = result.fetchall()

    # Fetch daily average
    avg_result = await db.execute(_DAILY_AVG_SQL)
    daily_avg = avg_result.scalar() or 1.0

    # Fetch top causes
    causes_result = await db.execute(_CAUSES_SQL, {"dow": pg_dow, "month": month})
    cause_rows = causes_result.fetchall()

    # Build hourly risk curve
    hour_data = {row.hour: row for row in hourly_rows}
    total_today_type = sum(row.cnt for row in hourly_rows)
    avg_per_hour = total_today_type / 24 if total_today_type > 0 else 1.0

    hourly_risks = []
    peak_hours = []
    for h in range(24):
        row = hour_data.get(h)
        count = row.cnt if row else 0
        risk_index = round(count / avg_per_hour, 2) if avg_per_hour > 0 else 0.0
        hourly_risks.append(HourlyRisk(
            hour=h,
            risk_index=risk_index,
            accident_count=count,
            label=_HOUR_LABELS[h],
        ))
        if risk_index >= 1.5:
            peak_hours.append(h)

    # Compute relative risk vs annual average
    # Count distinct similar days in dataset
    similar_day_count = max(1, total_today_type / max(daily_avg, 0.1))
    avg_accidents_today_type = total_today_type / max(similar_day_count, 1)
    relative_risk = round(avg_accidents_today_type / max(daily_avg, 0.1), 2)

    # Risk level
    if relative_risk >= 1.5:
        risk_level = "high"
    elif relative_risk >= 1.2:
        risk_level = "elevated"
    elif relative_risk >= 0.8:
        risk_level = "moderate"
    else:
        risk_level = "low"

    # Build risk label
    time_context = ""
    if month in (6, 7, 8, 9):
        time_context = " in monsoon season"
    elif month in (11, 12, 1):
        time_context = " in winter fog season"
    risk_label = f"{risk_level.title()} — {day_name}{time_context}"

    # Top causes with warnings
    total_cause_count = sum(row.cnt for row in cause_rows)
    top_causes = []
    for row in cause_rows[:4]:
        pct = round(row.cnt / total_cause_count * 100, 1) if total_cause_count > 0 else 0
        warning = _CAUSE_WARNINGS.get(
            row.cause,
            f"{row.cause.replace('_', ' ').title()} is a common cause on {day_name}s"
        )
        top_causes.append(CauseAlert(
            cause=row.cause.replace("_", " ").title(),
            percentage=pct,
            warning=warning,
        ))

    return RiskForecast(
        risk_level=risk_level,
        risk_label=risk_label,
        relative_risk=relative_risk,
        hourly_risks=hourly_risks,
        top_causes=top_causes,
        peak_danger_hours=peak_hours,
        day_of_week=day_name,
        month=month_name,
        total_historical_accidents=total_today_type,
    )
