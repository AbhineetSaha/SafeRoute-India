from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Enum, Index, BigInteger, text
)
from sqlalchemy.dialects.postgresql import JSONB
from geoalchemy2 import Geometry
from app.db.base import Base
import enum


class SafetyPOIType(str, enum.Enum):
    police_station = "police_station"
    hospital = "hospital"
    fire_station = "fire_station"
    pharmacy = "pharmacy"
    street_light = "street_light"
    bus_stop = "bus_stop"
    metro_station = "metro_station"


class SafetyPOI(Base):
    __tablename__ = "safety_pois"

    id = Column(Integer, primary_key=True, index=True)

    poi_type = Column(
        Enum(SafetyPOIType, name="safety_poi_type_enum"),
        nullable=False,
    )
    name = Column(String(255), nullable=True)

    # Location
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    geom = Column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )

    osm_id = Column(BigInteger, unique=True, nullable=True)
    state = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    metadata = Column(JSONB, nullable=True)

    created_at = Column(DateTime, server_default=text("NOW()"), nullable=False)

    __table_args__ = (
        Index(
            "idx_safety_pois_geom",
            "geom",
            postgresql_using="gist",
        ),
        Index("idx_safety_pois_type", "poi_type"),
    )
