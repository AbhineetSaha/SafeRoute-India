"""Router for Daily Risk Forecast — /api/v1/forecast/today."""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.db.session import get_db
from app.schemas.forecast import RiskForecast
from app.services.forecast import compute_forecast
from app.core.config import get_settings

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.get("/today", response_model=RiskForecast)
@limiter.limit(f"{settings.rate_limit_requests}/minute")
async def today_forecast(
    request: Request,
    lat: float = Query(None, ge=6.0, le=37.0, description="Optional latitude for regional forecast"),
    lon: float = Query(None, ge=68.0, le=98.0, description="Optional longitude for regional forecast"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get today's road safety forecast based on historical accident patterns.

    Analyzes accidents on the same day-of-week and month across the full dataset
    to produce a risk level, hourly danger curve, and top cause warnings.
    """
    return await compute_forecast(db, lat=lat, lon=lon)
