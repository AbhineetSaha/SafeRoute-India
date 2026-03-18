"""Schemas for the Safety Corridor Finder feature."""
from pydantic import BaseModel, Field
from typing import List, Optional, Tuple


class CorridorRequest(BaseModel):
    latitude: float = Field(..., ge=6.0, le=37.0)
    longitude: float = Field(..., ge=68.0, le=98.0)
    segment_risks: List[dict] = Field(description="Pre-computed segment_risks array from route scoring")


class SafeStretch(BaseModel):
    start: Tuple[float, float]
    end: Tuple[float, float]
    risk_score: float
    police_nearby: int = 0
    hospitals_nearby: int = 0
    reason: str  # e.g. "Low accident history, police station 400m away"


class IntermediateWarning(BaseModel):
    risk_score: float
    top_risk_factor: Optional[str]
    distance_from_current_km: float


class SafetyCorridorResponse(BaseModel):
    current_segment_index: int
    current_risk_score: float
    current_risk_factor: Optional[str]
    safe_stretch: Optional[SafeStretch] = None
    distance_to_safety_km: float = Field(description="Distance to next safe stretch. 0 if already safe.")
    estimated_minutes: float = Field(description="Estimated time to safe stretch at 40 km/h")
    intermediate_warnings: List[IntermediateWarning]
    is_currently_safe: bool
    message: str  # Human-readable summary
