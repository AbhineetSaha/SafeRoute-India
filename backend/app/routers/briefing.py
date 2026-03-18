"""
AI Safety Briefing endpoint — generates natural-language safety
briefings for routes with specific warnings, recommendations,
and danger zones.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.db.session import get_db
from app.schemas.briefing import BriefingRequest, SafetyBriefing
from app.services.briefing import generate_briefing
from app.core.config import get_settings

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter(prefix="/routes", tags=["briefing"])


@router.post("/briefing", response_model=SafetyBriefing)
@limiter.limit(f"{settings.rate_limit_requests}/minute")
async def route_briefing(
    request: Request,
    payload: BriefingRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate an AI-powered safety briefing for a route.

    Analyzes accident clusters along the route and produces:
    - A natural-language summary of the route's safety profile
    - Specific warnings based on accident patterns
    - Actionable recommendations for the traveler
    - Identified danger zones with their locations and reasons

    Uses an LLM (Claude/GPT) when configured, otherwise falls back
    to a rule-based template engine.
    """
    return await generate_briefing(
        db=db,
        route_geometry=payload.route_geometry,
        departure_hour=payload.departure_hour,
        women_safety_mode=payload.women_safety_mode,
    )
