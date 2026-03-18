from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.db.session import get_db
from app.schemas.accident import HotspotResponse
from app.core.logging import logger

router = APIRouter(prefix="/accidents", tags=["accidents"])


@router.get("/hotspots", response_model=List[HotspotResponse])
async def get_hotspots(
    lat: float = Query(..., ge=8.0, le=37.0, description="Centre latitude"),
    lon: float = Query(..., ge=68.0, le=97.5, description="Centre longitude"),
    radius_km: float = Query(10.0, ge=0.5, le=100.0, description="Search radius in km"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """
    Return accident hotspots near a point.
    Clusters accidents within 500m cells and returns the most dangerous clusters.
    """
    radius_m = radius_km * 1000

    sql = text(
        """
        WITH nearby AS (
            SELECT
                ST_X(ST_SnapToGrid(geom, 0.005)) AS grid_lon,
                ST_Y(ST_SnapToGrid(geom, 0.005)) AS grid_lat,
                severity,
                COUNT(*) AS cnt
            FROM accidents
            WHERE ST_DWithin(
                geom::geography,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :radius_m
            )
            GROUP BY grid_lon, grid_lat, severity
        ),
        clusters AS (
            SELECT
                grid_lat,
                grid_lon,
                SUM(cnt) AS total_accidents,
                SUM(CASE severity
                    WHEN 'fatal'       THEN cnt * 10.0
                    WHEN 'grievous'    THEN cnt * 4.0
                    WHEN 'minor'       THEN cnt * 1.5
                    ELSE cnt * 0.5
                END) AS weighted_score,
                (array_agg(severity ORDER BY cnt DESC))[1] AS dominant_severity
            FROM nearby
            GROUP BY grid_lat, grid_lon
        )
        SELECT *
        FROM clusters
        WHERE total_accidents >= 1
        ORDER BY weighted_score DESC
        LIMIT :limit
        """
    )

    result = await db.execute(sql, {"lat": lat, "lon": lon, "radius_m": radius_m, "limit": limit})
    rows = result.fetchall()

    return [
        HotspotResponse(
            latitude=row.grid_lat,
            longitude=row.grid_lon,
            accident_count=row.total_accidents,
            weighted_score=round(float(row.weighted_score), 2),
            dominant_severity=row.dominant_severity or "unknown",
        )
        for row in rows
    ]


@router.get("/stats")
async def get_stats(
    state: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Summary statistics from the accident database."""
    where = "WHERE state = :state" if state else ""
    params = {"state": state} if state else {}

    sql = text(
        f"""
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE severity = 'fatal') AS fatal,
            COUNT(*) FILTER (WHERE severity = 'grievous') AS grievous,
            COUNT(*) FILTER (WHERE severity = 'minor') AS minor,
            COUNT(DISTINCT state) AS states_covered,
            MIN(accident_date) AS earliest_date,
            MAX(accident_date) AS latest_date
        FROM accidents
        {where}
        """
    )

    result = await db.execute(sql, params)
    row = result.fetchone()

    return {
        "total_accidents": row.total,
        "fatal": row.fatal,
        "grievous": row.grievous,
        "minor": row.minor,
        "states_covered": row.states_covered,
        "date_range": {
            "from": str(row.earliest_date) if row.earliest_date else None,
            "to": str(row.latest_date) if row.latest_date else None,
        },
    }
