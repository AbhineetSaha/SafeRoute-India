from sqlalchemy import Column, Integer, Float, String, DateTime, text
from sqlalchemy.dialects.postgresql import JSONB
from geoalchemy2 import Geometry
from app.db.base import Base


class RouteCache(Base):
    __tablename__ = "route_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(64), unique=True, nullable=False, index=True)

    origin_lat = Column(Float, nullable=False)
    origin_lon = Column(Float, nullable=False)
    dest_lat = Column(Float, nullable=False)
    dest_lon = Column(Float, nullable=False)

    routes_json = Column(JSONB, nullable=False)
    scored_at = Column(DateTime, server_default=text("NOW()"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
