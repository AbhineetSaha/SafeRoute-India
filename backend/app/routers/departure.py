"""Router for Departure Time Optimizer — /api/v1/routes/optimal-departure."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.db.session import get_db
from app.schemas.departure import OptimalDepartureRequest, OptimalDepartureResponse
from app.services import routing as routing_svc
from app.services.departure_optimizer import compute_optimal_departure
from app.core.logging import logger
from app.core.config import get_settings

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter(prefix="/routes", tags=["departure"])


@router.post("/optimal-departure", response_model=OptimalDepartureResponse)
@limiter.limit(f"{settings.rate_limit_requests}/minute")
async def optimal_departure(
    request: Request,
    payload: OptimalDepartureRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Compute safety scores for every hour of the day for a given route.

    Returns a 24-hour safety profile showing which departure time is safest
    and which is most dangerous, based on historical accident patterns.
    """
    try:
        raw_routes = await routing_svc.get_routes(
            origin_lat=payload.origin_lat,
            origin_lon=payload.origin_lon,
            dest_lat=payload.dest_lat,
            dest_lon=payload.dest_lon,
            alternatives=1,
        )
    except Exception as e:
        logger.error("routing_failed_departure", error=str(e))
        raise HTTPException(status_code=502, detail="Routing service unavailable.")

    if not raw_routes:
        raise HTTPException(status_code=404, detail="No route found between the given points.")

    route = raw_routes[0]
    coords = route["geometry"]
    distance_km = route["distance_km"]
    duration_minutes = route["duration_minutes"]

    result = await compute_optimal_departure(
        db=db,
        coords=coords,
        route_distance_km=distance_km,
        route_duration_minutes=duration_minutes,
        window_start=payload.window_start,
        window_end=payload.window_end,
    )
    return result
