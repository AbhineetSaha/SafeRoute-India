from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Tuple
from enum import Enum


class RiskLevel(str, Enum):
    low = "low"
    moderate = "moderate"
    high = "high"
    very_high = "very_high"


class LightingScore(str, Enum):
    good = "good"
    moderate = "moderate"
    poor = "poor"
    unknown = "unknown"


class Coordinate(BaseModel):
    lat: float = Field(..., ge=6.0, le=37.0, description="Latitude (India: 6-37)")
    lon: float = Field(..., ge=68.0, le=98.0, description="Longitude (India: 68-98)")


class RouteRequest(BaseModel):
    """Request body for scoring routes between two points in India."""
    origin: Coordinate = Field(description="Starting point coordinates within India")
    destination: Coordinate = Field(description="End point coordinates within India")
    departure_hour: Optional[int] = Field(
        None, ge=0, le=23, description="Hour of departure (0-23) for time-aware scoring. Rush hours (7-9,18-21) and night (22-4) have elevated weights."
    )
    alternatives: int = Field(default=3, ge=1, le=3, description="Number of alternative routes to fetch and score (1-3)")
    women_safety_mode: bool = Field(default=False, description="Enable enhanced scoring with infrastructure safety factors")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "origin": {"lat": 28.6139, "lon": 77.2090},
                    "destination": {"lat": 28.4595, "lon": 77.0266},
                    "departure_hour": 18,
                    "alternatives": 3,
                    "women_safety_mode": False,
                }
            ]
        }
    }

    @field_validator("destination")
    @classmethod
    def origin_dest_differ(cls, v, info):
        if "origin" in info.data:
            o = info.data["origin"]
            if abs(o.lat - v.lat) < 0.0001 and abs(o.lon - v.lon) < 0.0001:
                raise ValueError("Origin and destination must be different locations")
        return v


class WomenSafetyFactors(BaseModel):
    police_stations_nearby: int
    hospitals_nearby: int
    community_reports_nearby: int
    lighting_score: LightingScore = LightingScore.unknown


class AccidentSummary(BaseModel):
    total_accidents: int
    fatal_count: int
    grievous_count: int
    minor_count: int
    most_common_cause: Optional[str]
    peak_hour: Optional[int]


class SegmentRisk(BaseModel):
    """Risk assessment for a ~500m segment of a route."""
    start: Tuple[float, float]  # (lat, lon)
    end: Tuple[float, float]    # (lat, lon)
    risk_score: float = Field(..., ge=0.0, le=1.0, description="0.0 = safe, 1.0 = dangerous")
    top_risk_factor: Optional[str] = None  # e.g. "fatal_history", "night_hours", "drunk_driving"


class CauseBreakdown(BaseModel):
    cause: str
    count: int
    percentage: float


class WeatherBreakdown(BaseModel):
    condition: str
    count: int
    percentage: float


class TopCause(BaseModel):
    cause: str
    percentage: float
    is_controllable: bool


class RiskProfile(BaseModel):
    """Breakdown of *why* a route is dangerous — cause types, weather, controllability."""
    cause_breakdown: List[CauseBreakdown]
    weather_breakdown: List[WeatherBreakdown]
    controllability: float = Field(..., ge=0.0, le=1.0, description="1.0 = all driver-controllable, 0.0 = all environmental")
    controllability_label: str  # "high", "moderate", "low"
    top_causes: List[TopCause]


class RecommendationFactor(BaseModel):
    """A single reason why one route is recommended over alternatives."""
    category: str  # "score", "fatal", "severe", "danger_zones", "cause_profile", "distance_tradeoff", "infrastructure"
    short: str  # one-line advantage, e.g. "3 fewer fatal accidents"
    detail: Optional[str] = None
    advantage_magnitude: float = Field(..., ge=0.0, le=1.0)


class RecommendationExplanation(BaseModel):
    """Structured explanation of why a route is recommended."""
    headline: str
    factors: List[RecommendationFactor]
    score_comparison: str  # e.g. "Score: 87 vs 85 vs 72"
    close_call: bool = False
    close_call_note: Optional[str] = None


class ScoredRoute(BaseModel):
    route_index: int
    geometry: List[Tuple[float, float]]  # [[lat, lon], ...]
    distance_km: float
    duration_minutes: float
    safety_score: int = Field(..., ge=0, le=100, description="100 = safest")
    risk_level: RiskLevel
    accident_count_nearby: int
    accident_summary: AccidentSummary
    summary: str  # human-readable route description
    instructions: List[str]
    women_safety_factors: Optional[WomenSafetyFactors] = None
    base_safety_score: Optional[int] = None
    segment_risks: Optional[List[SegmentRisk]] = None
    risk_profile: Optional[RiskProfile] = None

    class Config:
        from_attributes = True


class RouteResponse(BaseModel):
    routes: List[ScoredRoute]
    recommended_index: int
    recommendation_explanation: Optional[RecommendationExplanation] = None
    origin_address: Optional[str] = None
    destination_address: Optional[str] = None
    data_coverage_note: str = ""
