from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Enum, Index, SmallInteger, Text, text
)
from geoalchemy2 import Geometry
from app.db.base import Base
import enum


class ReportType(str, enum.Enum):
    harassment = "harassment"
    poor_lighting = "poor_lighting"
    unsafe_area = "unsafe_area"
    stalking = "stalking"
    unsafe_transport = "unsafe_transport"
    positive_safe_area = "positive_safe_area"
    other = "other"


class ReportStatus(str, enum.Enum):
    pending = "pending"
    verified = "verified"
    dismissed = "dismissed"


class CommunityReport(Base):
    __tablename__ = "community_reports"

    id = Column(Integer, primary_key=True, index=True)

    # Report details
    report_type = Column(
        Enum(ReportType, name="report_type_enum"),
        nullable=False,
    )

    # Location
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    geom = Column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )

    description = Column(Text, nullable=True)
    severity = Column(SmallInteger, default=3)

    # Time
    time_of_incident = Column(DateTime, nullable=True)
    hour_of_incident = Column(Integer, nullable=True)

    # Reporter
    reporter_id = Column(String(64), nullable=True)

    # Community validation
    upvotes = Column(Integer, default=0)
    status = Column(
        Enum(ReportStatus, name="report_status_enum"),
        nullable=False,
        default=ReportStatus.pending,
    )

    created_at = Column(DateTime, server_default=text("NOW()"), nullable=False)
    expires_at = Column(DateTime, server_default=text("NOW() + INTERVAL '6 months'"), nullable=False)

    __table_args__ = (
        Index(
            "idx_community_reports_geom",
            "geom",
            postgresql_using="gist",
        ),
        Index(
            "idx_community_reports_type_created",
            "report_type",
            "created_at",
        ),
        Index("idx_community_reports_status", "status"),
    )
