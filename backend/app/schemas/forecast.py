"""Schemas for the Daily Risk Forecast feature."""
from pydantic import BaseModel, Field
from typing import List, Optional


class HourlyRisk(BaseModel):
    hour: int = Field(..., ge=0, le=23)
    risk_index: float = Field(description="Relative risk vs. daily average. 1.0 = average, 2.0 = double")
    accident_count: int = Field(description="Historical accidents at this hour on similar days")
    label: str  # e.g. "8:00 AM"


class CauseAlert(BaseModel):
    cause: str
    percentage: float
    warning: str  # e.g. "Drunk driving peaks after 10 PM on Fridays"


class RiskForecast(BaseModel):
    risk_level: str  # "low", "moderate", "elevated", "high"
    risk_label: str  # e.g. "Elevated — Friday evening in monsoon season"
    relative_risk: float = Field(description="Today vs. annual average. >1.0 means riskier than average")
    hourly_risks: List[HourlyRisk]
    top_causes: List[CauseAlert]
    peak_danger_hours: List[int]
    day_of_week: str  # e.g. "Friday"
    month: str  # e.g. "March"
    total_historical_accidents: int = Field(description="Total accidents on similar days in the dataset")
