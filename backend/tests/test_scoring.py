"""Tests for the scoring engine's pure functions."""
import math
from datetime import date, timedelta

from app.services.scoring import (
    _time_weight,
    _recency_weight,
    _score_from_density,
    _risk_level,
    _build_linestring_wkt,
    SEVERITY_WEIGHTS,
)
from app.schemas.route import RiskLevel


class TestTimeWeight:
    def test_none_returns_1(self):
        assert _time_weight(None) == 1.0

    def test_peak_morning(self):
        assert _time_weight(7) == 1.4
        assert _time_weight(8) == 1.4

    def test_peak_evening(self):
        assert _time_weight(18) == 1.4
        assert _time_weight(19) == 1.4
        assert _time_weight(20) == 1.4
        assert _time_weight(21) == 1.4

    def test_night(self):
        assert _time_weight(22) == 1.6
        assert _time_weight(0) == 1.6
        assert _time_weight(2) == 1.6

    def test_offpeak(self):
        assert _time_weight(10) == 1.0
        assert _time_weight(14) == 1.0
        assert _time_weight(16) == 1.0


class TestRecencyWeight:
    def test_none_date_returns_moderate(self):
        assert _recency_weight(None) == 0.5

    def test_today_returns_near_1(self):
        w = _recency_weight(date.today())
        assert 0.99 <= w <= 1.0

    def test_old_date_returns_low(self):
        old = date.today() - timedelta(days=3 * 365)
        w = _recency_weight(old)
        assert w < 0.4  # ~e^(-1) = 0.37

    def test_decays_monotonically(self):
        w1 = _recency_weight(date.today() - timedelta(days=30))
        w2 = _recency_weight(date.today() - timedelta(days=365))
        w3 = _recency_weight(date.today() - timedelta(days=730))
        assert w1 > w2 > w3


class TestScoreFromDensity:
    def test_zero_density_is_100(self):
        assert _score_from_density(0.0) == 100

    def test_low_density(self):
        score = _score_from_density(1.0)
        assert 70 <= score <= 75  # ~72

    def test_moderate_density(self):
        score = _score_from_density(3.0)
        assert 35 <= score <= 40  # ~37

    def test_high_density(self):
        score = _score_from_density(10.0)
        assert score < 10

    def test_very_high_density_floors_at_0(self):
        score = _score_from_density(100.0)
        assert score == 0

    def test_returns_int(self):
        assert isinstance(_score_from_density(2.5), int)

    def test_always_0_to_100(self):
        for d in [0, 0.1, 0.5, 1, 2, 3, 5, 10, 20, 50, 100]:
            score = _score_from_density(d)
            assert 0 <= score <= 100


class TestRiskLevel:
    def test_low(self):
        assert _risk_level(100) == RiskLevel.low
        assert _risk_level(75) == RiskLevel.low

    def test_moderate(self):
        assert _risk_level(74) == RiskLevel.moderate
        assert _risk_level(50) == RiskLevel.moderate

    def test_high(self):
        assert _risk_level(49) == RiskLevel.high
        assert _risk_level(25) == RiskLevel.high

    def test_very_high(self):
        assert _risk_level(24) == RiskLevel.very_high
        assert _risk_level(0) == RiskLevel.very_high


class TestBuildLinestringWkt:
    def test_basic(self):
        coords = [(28.6139, 77.2090), (28.4595, 77.0266)]
        wkt = _build_linestring_wkt(coords)
        assert wkt == "LINESTRING(77.209 28.6139, 77.0266 28.4595)"

    def test_three_points(self):
        coords = [(10.0, 20.0), (11.0, 21.0), (12.0, 22.0)]
        wkt = _build_linestring_wkt(coords)
        assert "LINESTRING" in wkt
        assert wkt.count(",") == 2


class TestSeverityWeights:
    def test_fatal_is_highest(self):
        assert SEVERITY_WEIGHTS["fatal"] > SEVERITY_WEIGHTS["grievous"]
        assert SEVERITY_WEIGHTS["grievous"] > SEVERITY_WEIGHTS["minor"]
        assert SEVERITY_WEIGHTS["minor"] > SEVERITY_WEIGHTS["damage_only"]

    def test_unknown_exists(self):
        assert "unknown" in SEVERITY_WEIGHTS
