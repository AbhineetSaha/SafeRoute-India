from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ReportCreate(BaseModel):
    report_type: str = Field(..., description="One of: harassment, poor_lighting, unsafe_area, stalking, unsafe_transport, positive_safe_area, other")
    latitude: float = Field(..., ge=6.5, le=37.0)
    longitude: float = Field(..., ge=68.0, le=97.5)
    description: Optional[str] = Field(None, max_length=500)
    severity: int = Field(default=3, ge=1, le=5)
    time_of_incident: Optional[datetime] = None


class ReportResponse(BaseModel):
    id: int
    report_type: str
    latitude: float
    longitude: float
    description: Optional[str] = None
    severity: int
    time_of_incident: Optional[datetime] = None
    upvotes: int
    status: str
    created_at: datetime
    expires_at: datetime

    class Config:
        from_attributes = True


class ReportNearby(BaseModel):
    id: int
    report_type: str
    latitude: float
    longitude: float
    description: Optional[str] = None
    severity: int
    upvotes: int
    status: str
    created_at: datetime
    distance_m: Optional[float] = None
