"""Tests for the recommendation explanation engine."""
import pytest

from app.schemas.route import (
    ScoredRoute,
    AccidentSummary,
    RiskLevel,
    SegmentRisk,
    RiskProfile,
    WomenSafetyFactors,
    LightingScore,
)
from app.services.recommendation import build_recommendation_explanation


def _make_route(
    index: int = 0,
    score: int = 80,
    fatals: int = 0,
    grievous: int = 0,
    minor: int = 0,
    distance_km: float = 10.0,
    duration_minutes: float = 15.0,
    segment_risks: list | None = None,
    risk_profile: RiskProfile | None = None,
    women_safety_factors: WomenSafetyFactors | None = None,
) -> ScoredRoute:
    """Helper to build a ScoredRoute with minimal boilerplate."""
    total = fatals + grievous + minor
    return ScoredRoute(
        route_index=index,
        geometry=[(28.6, 77.2), (28.5, 77.1)],
        distance_km=distance_km,
        duration_minutes=duration_minutes,
        safety_score=score,
        risk_level=RiskLevel.low if score >= 75 else RiskLevel.moderate if score >= 50 else RiskLevel.high,
        accident_count_nearby=total,
        accident_summary=AccidentSummary(
            total_accidents=total,
            fatal_count=fatals,
            grievous_count=grievous,
            minor_count=minor,
            most_common_cause="over_speeding" if total > 0 else None,
            peak_hour=18 if total > 0 else None,
        ),
        summary="Test route",
        instructions=[],
        segment_risks=segment_risks,
        risk_profile=risk_profile,
        women_safety_factors=women_safety_factors,
    )


def _make_risk_profile(controllability: float = 0.5) -> RiskProfile:
    return RiskProfile(
        cause_breakdown=[],
        weather_breakdown=[],
        controllability=controllability,
        controllability_label="high" if controllability >= 0.6 else "moderate",
        top_causes=[],
    )


class TestClearWinner:
    def test_large_score_gap(self):
        routes = [
            _make_route(0, score=90, fatals=0),
            _make_route(1, score=65, fatals=5, grievous=3),
        ]
        exp = build_recommendation_explanation(routes, 0)

        assert exp.close_call is False
        assert "25 points safer" in exp.factors[0].short or any(
            "fatal" in f.short.lower() for f in exp.factors
        )
        assert exp.score_comparison == "Score: 90 vs 65"

    def test_fatal_advantage(self):
        routes = [
            _make_route(0, score=90, fatals=0),
            _make_route(1, score=65, fatals=3),
        ]
        exp = build_recommendation_explanation(routes, 0)

        fatal_factors = [f for f in exp.factors if f.category == "fatal"]
        assert len(fatal_factors) == 1
        assert "fatal" in fatal_factors[0].short.lower()


class TestCloseCall:
    def test_close_scores(self):
        routes = [
            _make_route(0, score=87, fatals=1, grievous=2),
            _make_route(1, score=85, fatals=2, grievous=2),
        ]
        exp = build_recommendation_explanation(routes, 0)

        assert exp.close_call is True
        assert exp.close_call_note is not None
        assert "tied" in exp.close_call_note.lower() or "nearly" in exp.close_call_note.lower()

    def test_identical_scores(self):
        routes = [
            _make_route(0, score=85),
            _make_route(1, score=85),
        ]
        exp = build_recommendation_explanation(routes, 0)

        assert exp.close_call is True


class TestThreeRoutes:
    def test_three_route_comparison(self):
        routes = [
            _make_route(0, score=90),
            _make_route(1, score=75),
            _make_route(2, score=60),
        ]
        exp = build_recommendation_explanation(routes, 0)

        assert "90" in exp.score_comparison
        assert "75" in exp.score_comparison
        assert "60" in exp.score_comparison
        assert exp.score_comparison.count("vs") == 2


class TestSingleRoute:
    def test_only_route(self):
        routes = [_make_route(0, score=80)]
        exp = build_recommendation_explanation(routes, 0)

        assert "only" in exp.headline.lower() or "Only" in exp.headline
        assert exp.factors == []
        assert exp.close_call is False


class TestDistanceTradeoff:
    def test_longer_but_safer(self):
        routes = [
            _make_route(0, score=88, distance_km=15.0),
            _make_route(1, score=70, distance_km=10.0),
        ]
        exp = build_recommendation_explanation(routes, 0)

        tradeoff_factors = [f for f in exp.factors if f.category == "distance_tradeoff"]
        assert len(tradeoff_factors) == 1
        assert "longer" in tradeoff_factors[0].short.lower()

    def test_shorter_and_safer(self):
        routes = [
            _make_route(0, score=88, distance_km=8.0),
            _make_route(1, score=70, distance_km=15.0),
        ]
        exp = build_recommendation_explanation(routes, 0)

        tradeoff_factors = [f for f in exp.factors if f.category == "distance_tradeoff"]
        assert len(tradeoff_factors) == 1
        assert "shorter" in tradeoff_factors[0].short.lower()


class TestDangerZones:
    def test_fewer_danger_zones(self):
        routes = [
            _make_route(0, score=85, segment_risks=[
                SegmentRisk(start=(28.6, 77.2), end=(28.55, 77.15), risk_score=0.3, top_risk_factor=None),
            ]),
            _make_route(1, score=80, segment_risks=[
                SegmentRisk(start=(28.6, 77.2), end=(28.55, 77.15), risk_score=0.7, top_risk_factor="fatal_history"),
                SegmentRisk(start=(28.55, 77.15), end=(28.5, 77.1), risk_score=0.6, top_risk_factor="night_hours"),
            ]),
        ]
        exp = build_recommendation_explanation(routes, 0)

        dz_factors = [f for f in exp.factors if f.category == "danger_zones"]
        assert len(dz_factors) == 1
        assert "danger zone" in dz_factors[0].short.lower()

    def test_no_segment_risks(self):
        """Should not crash when segment_risks is None."""
        routes = [
            _make_route(0, score=85, segment_risks=None),
            _make_route(1, score=80, segment_risks=None),
        ]
        exp = build_recommendation_explanation(routes, 0)
        assert exp.headline  # should still produce an explanation


class TestWomenSafety:
    def test_infrastructure_advantage(self):
        routes = [
            _make_route(0, score=85, women_safety_factors=WomenSafetyFactors(
                police_stations_nearby=5,
                hospitals_nearby=3,
                community_reports_nearby=0,
                lighting_score=LightingScore.unknown,
            )),
            _make_route(1, score=80, women_safety_factors=WomenSafetyFactors(
                police_stations_nearby=1,
                hospitals_nearby=1,
                community_reports_nearby=2,
                lighting_score=LightingScore.unknown,
            )),
        ]
        exp = build_recommendation_explanation(routes, 0)

        infra_factors = [f for f in exp.factors if f.category == "infrastructure"]
        assert len(infra_factors) == 1


class TestControllability:
    def test_higher_controllability(self):
        routes = [
            _make_route(0, score=85, risk_profile=_make_risk_profile(0.8)),
            _make_route(1, score=80, risk_profile=_make_risk_profile(0.3)),
        ]
        exp = build_recommendation_explanation(routes, 0)

        ctrl_factors = [f for f in exp.factors if f.category == "cause_profile"]
        assert len(ctrl_factors) == 1
        assert "controllable" in ctrl_factors[0].short.lower()
