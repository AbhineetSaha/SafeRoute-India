from pydantic import BaseModel, Field
from typing import List, Optional


class SOSRequest(BaseModel):
    latitude: float = Field(..., ge=6.0, le=37.0)
    longitude: float = Field(..., ge=68.0, le=98.0)
    women_safety_mode: bool = False


class NearbyFacility(BaseModel):
    poi_type: str
    name: Optional[str] = None
    distance_m: float
    latitude: float
    longitude: float


class KnownHazard(BaseModel):
    hazard_type: str
    description: Optional[str] = None
    severity: int
    distance_m: float


class SOSContext(BaseModel):
    location_description: Optional[str] = None
    nearest_police: Optional[NearbyFacility] = None
    nearest_hospital: Optional[NearbyFacility] = None
    known_hazards: List[KnownHazard] = []
    accident_profile: str = ""
    shareable_message: str
    emergency_numbers: List[dict] = [
        {"name": "Emergency", "number": "112"},
        {"name": "Women Helpline", "number": "1091"},
        {"name": "Police", "number": "100"},
        {"name": "Ambulance", "number": "108"},
    ]
    timestamp: str
