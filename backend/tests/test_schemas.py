"""Tests for Pydantic schema validation."""
import pytest
from pydantic import ValidationError
from app.schemas.route import Coordinate, RouteRequest


class TestCoordinate:
    def test_valid_india_coords(self):
        c = Coordinate(lat=28.6139, lon=77.2090)
        assert c.lat == 28.6139

    def test_rejects_lat_below_india(self):
        with pytest.raises(ValidationError):
            Coordinate(lat=5.0, lon=77.0)  # below 6

    def test_rejects_lat_above_india(self):
        with pytest.raises(ValidationError):
            Coordinate(lat=38.0, lon=77.0)  # above 37

    def test_rejects_lon_below_india(self):
        with pytest.raises(ValidationError):
            Coordinate(lat=20.0, lon=67.0)  # below 68

    def test_rejects_lon_above_india(self):
        with pytest.raises(ValidationError):
            Coordinate(lat=20.0, lon=99.0)  # above 98

    def test_boundary_values(self):
        Coordinate(lat=6.0, lon=68.0)   # min bounds
        Coordinate(lat=37.0, lon=98.0)  # max bounds


class TestRouteRequest:
    def test_valid_request(self):
        r = RouteRequest(
            origin=Coordinate(lat=28.6139, lon=77.2090),
            destination=Coordinate(lat=28.4595, lon=77.0266),
        )
        assert r.alternatives == 3  # default

    def test_rejects_same_origin_dest(self):
        with pytest.raises(ValidationError):
            RouteRequest(
                origin=Coordinate(lat=28.6139, lon=77.2090),
                destination=Coordinate(lat=28.6139, lon=77.2090),
            )

    def test_departure_hour_valid_range(self):
        r = RouteRequest(
            origin=Coordinate(lat=28.6, lon=77.2),
            destination=Coordinate(lat=28.4, lon=77.0),
            departure_hour=23,
        )
        assert r.departure_hour == 23

    def test_departure_hour_invalid(self):
        with pytest.raises(ValidationError):
            RouteRequest(
                origin=Coordinate(lat=28.6, lon=77.2),
                destination=Coordinate(lat=28.4, lon=77.0),
                departure_hour=25,
            )

    def test_women_safety_mode_default_false(self):
        r = RouteRequest(
            origin=Coordinate(lat=28.6, lon=77.2),
            destination=Coordinate(lat=28.4, lon=77.0),
        )
        assert r.women_safety_mode is False
