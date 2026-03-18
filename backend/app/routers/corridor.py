"""Router for Safety Corridor Finder — /api/v1/routes/safety-corridor."""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.db.session import get_db
from app.schemas.corridor import CorridorRequest, SafetyCorridorResponse
from app.services.safety_corridor import find_safety_corridor
from app.core.config import get_settings

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter(prefix="/routes", tags=["corridor"])


@router.post("/safety-corridor", response_model=SafetyCorridorResponse)
@limiter.limit(f"{settings.rate_limit_requests}/minute")
async def safety_corridor(
    request: Request,
    payload: CorridorRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Find the nearest safe stretch ahead on the route.

    Given a GPS position and pre-computed segment risks, scans forward
    to find the next low-risk segment with nearby infrastructure
    (police stations, hospitals).
    """
    return await find_safety_corridor(
        db=db,
        latitude=payload.latitude,
        longitude=payload.longitude,
        segment_risks=payload.segment_risks,
    )
