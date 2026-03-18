"""Schemas for the Departure Time Optimizer feature."""
from pydantic import BaseModel, Field
from typing import List, Optional


class OptimalDepartureRequest(BaseModel):
    origin_lat: float = Field(..., ge=6.0, le=37.0)
    origin_lon: float = Field(..., ge=68.0, le=98.0)
    dest_lat: float = Field(..., ge=6.0, le=37.0)
    dest_lon: float = Field(..., ge=68.0, le=98.0)
    window_start: Optional[int] = Field(None, ge=0, le=23, description="Start of time window (inclusive)")
    window_end: Optional[int] = Field(None, ge=0, le=23, description="End of time window (inclusive)")


class HourlyScore(BaseModel):
    hour: int = Field(..., ge=0, le=23)
    safety_score: int = Field(..., ge=0, le=100)
    risk_level: str
    label: str  # e.g. "8:00 AM"


class OptimalDepartureResponse(BaseModel):
    hourly_scores: List[HourlyScore]
    safest_hour: int
    safest_score: int
    worst_hour: int
    worst_score: int
    score_delta: int = Field(description="Difference between safest and most dangerous hour")
    route_distance_km: float
    route_duration_minutes: float
