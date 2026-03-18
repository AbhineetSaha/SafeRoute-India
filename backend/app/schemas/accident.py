from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date
from app.models.accident import Severity, RoadType, DataSource


class AccidentCreate(BaseModel):
    latitude: float = Field(..., ge=8.0, le=37.0)   # India bounding box
    longitude: float = Field(..., ge=68.0, le=97.5)
    state: Optional[str] = None
    district: Optional[str] = None
    city: Optional[str] = None
    road_name: Optional[str] = None
    accident_date: Optional[date] = None
    accident_hour: Optional[int] = Field(None, ge=0, le=23)
    severity: Severity = Severity.unknown
    road_type: Optional[RoadType] = None
    fatalities: int = 0
    injuries: int = 0
    cause: Optional[str] = None
    weather_condition: Optional[str] = None
    junction_type: Optional[str] = None
    source: DataSource = DataSource.manual
    external_id: Optional[str] = None


class AccidentResponse(AccidentCreate):
    id: int

    class Config:
        from_attributes = True


class HotspotResponse(BaseModel):
    latitude: float
    longitude: float
    accident_count: int
    weighted_score: float
    dominant_severity: str
    radius_km: float = 0.5
