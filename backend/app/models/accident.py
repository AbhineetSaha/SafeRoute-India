from datetime import datetime, date
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, Enum, Index, text
)
from sqlalchemy.dialects.postgresql import JSONB
from geoalchemy2 import Geometry
from app.db.base import Base
import enum


class Severity(str, enum.Enum):
    fatal = "fatal"
    grievous = "grievous"
    minor = "minor"
    damage_only = "damage_only"
    unknown = "unknown"


class RoadType(str, enum.Enum):
    national_highway = "national_highway"
    state_highway = "state_highway"
    district_road = "district_road"
    city_road = "city_road"
    expressway = "expressway"
    other = "other"


class DataSource(str, enum.Enum):
    irad = "irad"
    ncrb = "ncrb"
    data_gov_in = "data_gov_in"
    morth = "morth"
    manual = "manual"


class Accident(Base):
    __tablename__ = "accidents"

    id = Column(Integer, primary_key=True, index=True)

    # Location
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    geom = Column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )

    # Administrative
    state = Column(String(100), nullable=True, index=True)
    district = Column(String(100), nullable=True, index=True)
    city = Column(String(100), nullable=True, index=True)
    road_name = Column(String(255), nullable=True)

    # Accident details
    accident_date = Column(Date, nullable=True, index=True)
    accident_hour = Column(Integer, nullable=True)  # 0-23

    severity = Column(
        Enum(Severity, name="severity_enum"),
        nullable=False,
        default=Severity.unknown,
        index=True,
    )
    road_type = Column(
        Enum(RoadType, name="road_type_enum"),
        nullable=True,
        index=True,
    )

    fatalities = Column(Integer, default=0)
    injuries = Column(Integer, default=0)

    cause = Column(String(200), nullable=True)
    weather_condition = Column(String(100), nullable=True)
    junction_type = Column(String(100), nullable=True)

    # Source tracking
    source = Column(
        Enum(DataSource, name="data_source_enum"),
        nullable=False,
        default=DataSource.manual,
        index=True,
    )
    external_id = Column(String(200), nullable=True, unique=True)
    raw_data = Column(JSONB, nullable=True)

    created_at = Column(DateTime, server_default=text("NOW()"), nullable=False)
    updated_at = Column(DateTime, server_default=text("NOW()"), onupdate=datetime.utcnow)

    __table_args__ = (
        # Spatial index for fast ST_DWithin queries
        Index(
            "idx_accidents_geom",
            "geom",
            postgresql_using="gist",
        ),
        # Composite index for filtered spatial queries
        Index(
            "idx_accidents_severity_date",
            "severity",
            "accident_date",
        ),
        # Index for state-level queries
        Index("idx_accidents_state_district", "state", "district"),
    )
