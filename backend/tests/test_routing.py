"""Tests for routing service pure functions."""
from app.services.routing import haversine_km, polyline_length_km, route_cache_key


class TestHaversineKm:
    def test_same_point_is_zero(self):
        assert haversine_km(28.6139, 77.2090, 28.6139, 77.2090) == 0.0

    def test_delhi_to_gurgaon(self):
        # ~30 km straight-line
        d = haversine_km(28.6139, 77.2090, 28.4595, 77.0266)
        assert 20 < d < 30

    def test_mumbai_to_pune(self):
        # ~120 km straight-line
        d = haversine_km(19.0760, 72.8777, 18.5204, 73.8567)
        assert 100 < d < 150

    def test_short_distance(self):
        # ~1 km apart
        d = haversine_km(28.6139, 77.2090, 28.6230, 77.2090)
        assert 0.5 < d < 2.0

    def test_symmetric(self):
        d1 = haversine_km(28.6139, 77.2090, 19.0760, 72.8777)
        d2 = haversine_km(19.0760, 72.8777, 28.6139, 77.2090)
        assert abs(d1 - d2) < 0.001


class TestPolylineLengthKm:
    def test_single_point_is_zero(self):
        assert polyline_length_km([(28.6, 77.2)]) == 0.0

    def test_empty_is_zero(self):
        assert polyline_length_km([]) == 0.0

    def test_two_points(self):
        length = polyline_length_km([(28.6139, 77.2090), (28.4595, 77.0266)])
        assert length > 0
        # Should match haversine
        expected = haversine_km(28.6139, 77.2090, 28.4595, 77.0266)
        assert abs(length - expected) < 0.001

    def test_three_points_longer_than_direct(self):
        direct = polyline_length_km([(28.6, 77.2), (28.4, 77.0)])
        via_detour = polyline_length_km([(28.6, 77.2), (28.5, 77.5), (28.4, 77.0)])
        assert via_detour > direct


class TestRouteCacheKey:
    def test_deterministic(self):
        k1 = route_cache_key(28.6139, 77.2090, 28.4595, 77.0266)
        k2 = route_cache_key(28.6139, 77.2090, 28.4595, 77.0266)
        assert k1 == k2

    def test_different_for_different_coords(self):
        k1 = route_cache_key(28.6139, 77.2090, 28.4595, 77.0266)
        k2 = route_cache_key(19.0760, 72.8777, 18.5204, 73.8567)
        assert k1 != k2

    def test_length_is_32(self):
        k = route_cache_key(28.6139, 77.2090, 28.4595, 77.0266)
        assert len(k) == 32

    def test_hex_string(self):
        k = route_cache_key(28.6139, 77.2090, 28.4595, 77.0266)
        int(k, 16)  # should not raise
