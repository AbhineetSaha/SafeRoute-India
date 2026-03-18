from fastapi import APIRouter, Depends, HTTPException, Query, Header
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.db.session import get_db
from app.schemas.report import ReportCreate, ReportResponse, ReportNearby
from app.core.logging import logger

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/", response_model=ReportResponse)
async def create_report(
    body: ReportCreate,
    x_reporter_id: Optional[str] = Header(default="anonymous"),
    db: AsyncSession = Depends(get_db),
):
    """Create a new community safety report."""
    hour_of_incident = body.time_of_incident.hour if body.time_of_incident else None

    sql = text(
        """
        INSERT INTO community_reports
            (report_type, latitude, longitude, geom, description, severity,
             time_of_incident, hour_of_incident, reporter_id)
        VALUES
            (:report_type, :latitude, :longitude,
             ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326),
             :description, :severity, :time_of_incident, :hour_of_incident, :reporter_id)
        RETURNING id, report_type, latitude, longitude, description, severity,
                  time_of_incident, upvotes, status, created_at, expires_at
        """
    )

    result = await db.execute(sql, {
        "report_type": body.report_type,
        "latitude": body.latitude,
        "longitude": body.longitude,
        "description": body.description,
        "severity": body.severity,
        "time_of_incident": body.time_of_incident,
        "hour_of_incident": hour_of_incident,
        "reporter_id": x_reporter_id,
    })
    await db.commit()
    row = result.fetchone()

    return ReportResponse(
        id=row.id,
        report_type=row.report_type,
        latitude=row.latitude,
        longitude=row.longitude,
        description=row.description,
        severity=row.severity,
        time_of_incident=row.time_of_incident,
        upvotes=row.upvotes,
        status=row.status,
        created_at=row.created_at,
        expires_at=row.expires_at,
    )


@router.get("/nearby", response_model=List[ReportNearby])
async def get_nearby_reports(
    lat: float = Query(..., ge=6.5, le=37.0, description="Centre latitude"),
    lon: float = Query(..., ge=68.0, le=97.5, description="Centre longitude"),
    radius_km: float = Query(2.0, ge=0.1, le=50.0, description="Search radius in km"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Fetch nearby community reports within a radius."""
    radius_m = radius_km * 1000

    sql = text(
        """
        SELECT
            id, report_type, latitude, longitude, description, severity,
            upvotes, status, created_at,
            ST_Distance(
                geom::geography,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
            ) AS distance_m
        FROM community_reports
        WHERE ST_DWithin(
            geom::geography,
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
            :radius_m
        )
        AND status != 'dismissed'
        AND expires_at > NOW()
        ORDER BY created_at DESC
        LIMIT :limit
        """
    )

    result = await db.execute(sql, {
        "lat": lat, "lon": lon, "radius_m": radius_m, "limit": limit
    })
    rows = result.fetchall()

    return [
        ReportNearby(
            id=row.id,
            report_type=row.report_type,
            latitude=row.latitude,
            longitude=row.longitude,
            description=row.description,
            severity=row.severity,
            upvotes=row.upvotes,
            status=row.status,
            created_at=row.created_at,
            distance_m=round(float(row.distance_m), 1),
        )
        for row in rows
    ]


@router.post("/{report_id}/upvote", response_model=ReportResponse)
async def upvote_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Increment upvotes on a report. Auto-verifies at 5+ upvotes."""
    sql = text(
        """
        UPDATE community_reports
        SET upvotes = upvotes + 1,
            status = CASE WHEN upvotes + 1 >= 5 THEN 'verified'::report_status_enum ELSE status END
        WHERE id = :report_id
        RETURNING id, report_type, latitude, longitude, description, severity,
                  time_of_incident, upvotes, status, created_at, expires_at
        """
    )

    result = await db.execute(sql, {"report_id": report_id})
    await db.commit()
    row = result.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")

    return ReportResponse(
        id=row.id,
        report_type=row.report_type,
        latitude=row.latitude,
        longitude=row.longitude,
        description=row.description,
        severity=row.severity,
        time_of_incident=row.time_of_incident,
        upvotes=row.upvotes,
        status=row.status,
        created_at=row.created_at,
        expires_at=row.expires_at,
    )


@router.get("/heatmap")
async def get_report_heatmap(
    lat: float = Query(..., ge=6.5, le=37.0, description="Centre latitude"),
    lon: float = Query(..., ge=68.0, le=97.5, description="Centre longitude"),
    radius_km: float = Query(5.0, ge=0.5, le=50.0, description="Search radius in km"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Return grid-clustered community reports for heatmap display."""
    radius_m = radius_km * 1000

    sql = text(
        """
        WITH nearby AS (
            SELECT
                ROUND(latitude / 0.005) * 0.005 AS grid_lat,
                ROUND(longitude / 0.005) * 0.005 AS grid_lon,
                report_type,
                COUNT(*) AS cnt
            FROM community_reports
            WHERE ST_DWithin(
                geom::geography,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :radius_m
            )
            AND status != 'dismissed'
            AND expires_at > NOW()
            GROUP BY grid_lat, grid_lon, report_type
        ),
        clusters AS (
            SELECT
                grid_lat,
                grid_lon,
                SUM(cnt) AS report_count,
                (array_agg(report_type ORDER BY cnt DESC))[1] AS dominant_type
            FROM nearby
            GROUP BY grid_lat, grid_lon
        )
        SELECT *
        FROM clusters
        WHERE report_count >= 1
        ORDER BY report_count DESC
        LIMIT :limit
        """
    )

    result = await db.execute(sql, {
        "lat": lat, "lon": lon, "radius_m": radius_m, "limit": limit
    })
    rows = result.fetchall()

    return [
        {
            "latitude": float(row.grid_lat),
            "longitude": float(row.grid_lon),
            "report_count": row.report_count,
            "dominant_type": row.dominant_type,
        }
        for row in rows
    ]
