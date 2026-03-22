from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.db.session import get_db
from app.schemas.route import RouteRequest, RouteResponse, ScoredRoute
from app.services import routing as routing_svc
from app.services import scoring as scoring_svc
from app.services.recommendation import build_recommendation_explanation
from app.services.geocoding import reverse_geocode
from app.core.logging import logger
from app.core.config import get_settings

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter(prefix="/routes", tags=["routes"])


@router.post("/score", response_model=RouteResponse)
@limiter.limit(f"{settings.rate_limit_requests}/minute")
async def score_routes(
    request: Request,
    payload: RouteRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Score alternative routes for safety between two points in India.

    Fetches up to 3 alternative routes from the routing provider (OSRM/Google),
    then scores each using the accident database. Scoring factors include:
    accident severity, recency (3-year exponential decay), time-of-day risk,
    and route length normalization.

    Returns routes sorted with a recommended index pointing to the safest option.
    Rate limited to 100 requests/minute per IP.
    """
    try:
        raw_routes = await routing_svc.get_routes(
            origin_lat=payload.origin.lat,
            origin_lon=payload.origin.lon,
            dest_lat=payload.destination.lat,
            dest_lon=payload.destination.lon,
            alternatives=payload.alternatives,
            departure_hour=payload.departure_hour,
        )
    except Exception as e:
        logger.error("routing_failed", error=str(e))
        raise HTTPException(
            status_code=502,
            detail="Routing service is temporarily unavailable. Please try again in a moment.",
        )

    if not raw_routes:
        raise HTTPException(status_code=404, detail="No routes found between the given points")

    # Score routes sequentially (AsyncSession doesn't support concurrent queries)
    scores = []
    for r in raw_routes:
        if payload.women_safety_mode:
            score_data = await scoring_svc.score_route_women_safety(
                db, r["geometry"], payload.departure_hour
            )
        else:
            score_data = await scoring_svc.score_route(
                db, r["geometry"], payload.departure_hour
            )
        scores.append(score_data)

    scored_routes = []
    for route, score_data in zip(raw_routes, scores):
        scored_routes.append(
            ScoredRoute(
                route_index=route["route_index"],
                geometry=route["geometry"],
                distance_km=round(route["distance_km"], 2),
                duration_minutes=round(route["duration_minutes"], 1),
                safety_score=score_data["safety_score"],
                risk_level=score_data["risk_level"],
                accident_count_nearby=score_data["accident_count_nearby"],
                accident_summary=score_data["accident_summary"],
                summary=route["summary"],
                instructions=route["instructions"],
                women_safety_factors=score_data.get("women_safety_factors"),
                base_safety_score=score_data.get("base_safety_score"),
                segment_risks=score_data.get("segment_risks"),
                risk_profile=score_data.get("risk_profile"),
            )
        )

    # Recommended = highest safety score
    recommended_index = max(range(len(scored_routes)), key=lambda i: scored_routes[i].safety_score)

    # Build recommendation explanation
    explanation = build_recommendation_explanation(scored_routes, recommended_index)

    # Reverse geocode origin/dest in parallel (best-effort)
    origin_addr, dest_addr = None, None
    try:
        origin_addr, dest_addr = await asyncio.gather(
            reverse_geocode(payload.origin.lat, payload.origin.lon),
            reverse_geocode(payload.destination.lat, payload.destination.lon),
        )
    except Exception:
        pass  # non-critical

    # Data coverage note
    coverage_note = (
        "Accident data sourced from data.gov.in (MoRTH/NCRB) and iRAD. "
        "Coverage may vary by region."
    )

    return RouteResponse(
        routes=scored_routes,
        recommended_index=recommended_index,
        recommendation_explanation=explanation,
        origin_address=origin_addr,
        destination_address=dest_addr,
        data_coverage_note=coverage_note,
    )
