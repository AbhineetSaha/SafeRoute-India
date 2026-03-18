from pydantic import BaseModel, Field
from typing import List, Optional, Tuple


class BriefingRequest(BaseModel):
    route_geometry: List[Tuple[float, float]] = Field(
        ..., min_length=2, description="Route polyline as [(lat, lon), ...]"
    )
    departure_hour: Optional[int] = Field(None, ge=0, le=23)
    women_safety_mode: bool = False


class DangerZone(BaseModel):
    location_description: str
    latitude: float
    longitude: float
    reason: str
    severity: str  # "high", "moderate", "low"


class SafetyBriefing(BaseModel):
    summary: str
    warnings: List[str]
    recommendations: List[str]
    danger_zones: List[DangerZone]
