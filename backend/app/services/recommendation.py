"""
Route recommendation explanation engine.

Pure functions — no DB queries, no I/O.
Operates on already-scored ScoredRoute objects and produces a structured
explanation of why the recommended route was chosen.
"""
from typing import List, Optional

from app.schemas.route import (
    ScoredRoute,
    RecommendationExplanation,
    RecommendationFactor,
)


def build_recommendation_explanation(
    routes: List[ScoredRoute],
    recommended_index: int,
) -> RecommendationExplanation:
    """Compare the recommended route against alternatives and explain why."""
    if len(routes) <= 1:
        return RecommendationExplanation(
            headline="Only route available",
            factors=[],
            score_comparison=f"Score: {routes[0].safety_score}" if routes else "No routes",
            close_call=False,
        )

    rec = routes[recommended_index]
    alts = [r for i, r in enumerate(routes) if i != recommended_index]

    factors: List[RecommendationFactor] = []

    # --- 1. Safety score difference ---
    alt_scores = [a.safety_score for a in alts]
    second_best = max(alt_scores)
    score_delta = rec.safety_score - second_best

    if score_delta > 0:
        factors.append(RecommendationFactor(
            category="score",
            short=f"{score_delta} points safer overall",
            detail=f"Safety score {rec.safety_score} vs next best {second_best}",
            advantage_magnitude=min(0.6, max(0.1, score_delta / 100)),
        ))

    # --- 2. Fatal accidents ---
    rec_fatals = rec.accident_summary.fatal_count
    max_alt_fatals = max(a.accident_summary.fatal_count for a in alts)

    if rec_fatals < max_alt_fatals:
        diff = max_alt_fatals - rec_fatals
        if rec_fatals == 0:
            short = "No fatal accidents nearby"
        else:
            short = f"{diff} fewer fatal accident{'s' if diff != 1 else ''}"
        factors.append(RecommendationFactor(
            category="fatal",
            short=short,
            detail=f"{rec_fatals} fatal vs {max_alt_fatals} on worst alternative",
            advantage_magnitude=min(1.0, 0.7 + 0.3 * diff / max(max_alt_fatals, 1)),
        ))

    # --- 3. Severe accidents (fatal + grievous) ---
    rec_severe = rec.accident_summary.fatal_count + rec.accident_summary.grievous_count
    alt_severe = [a.accident_summary.fatal_count + a.accident_summary.grievous_count for a in alts]
    max_alt_severe = max(alt_severe)

    # Only add if there is a grievous difference beyond the fatal difference
    grievous_diff = max_alt_severe - rec_severe
    if grievous_diff > 0 and rec_fatals >= max_alt_fatals:
        # Only show if the advantage isn't already captured by the fatal factor
        factors.append(RecommendationFactor(
            category="severe",
            short=f"{grievous_diff} fewer severe accident{'s' if grievous_diff != 1 else ''}",
            detail=f"{rec_severe} severe (fatal+grievous) vs {max_alt_severe}",
            advantage_magnitude=min(0.7, 0.5 + 0.2 * grievous_diff / max(max_alt_severe, 1)),
        ))

    # --- 4. High-danger zones (segments with risk > 0.5) ---
    def count_danger_zones(route: ScoredRoute) -> int:
        if not route.segment_risks:
            return 0
        return sum(1 for s in route.segment_risks if s.risk_score > 0.5)

    rec_zones = count_danger_zones(rec)
    alt_zones = [count_danger_zones(a) for a in alts]
    max_alt_zones = max(alt_zones) if alt_zones else 0

    if rec_zones < max_alt_zones:
        diff = max_alt_zones - rec_zones
        if rec_zones == 0:
            short = f"Avoids {diff} high-danger zone{'s' if diff != 1 else ''}"
        else:
            short = f"{diff} fewer high-danger zone{'s' if diff != 1 else ''}"
        factors.append(RecommendationFactor(
            category="danger_zones",
            short=short,
            detail=f"{rec_zones} high-risk segments vs {max_alt_zones} on worst alt",
            advantage_magnitude=min(0.7, 0.4 + 0.3 * diff / max(max_alt_zones, 1)),
        ))

    # --- 5. Cause controllability ---
    if rec.risk_profile is not None:
        alt_controllability = [
            a.risk_profile.controllability for a in alts
            if a.risk_profile is not None
        ]
        if alt_controllability:
            min_alt_ctrl = min(alt_controllability)
            ctrl_diff = rec.risk_profile.controllability - min_alt_ctrl
            if ctrl_diff >= 0.1:
                factors.append(RecommendationFactor(
                    category="cause_profile",
                    short="Risks are more driver-controllable",
                    detail=f"Controllability: {rec.risk_profile.controllability:.0%} vs {min_alt_ctrl:.0%}",
                    advantage_magnitude=min(0.5, 0.3 * ctrl_diff),
                ))

    # --- 6. Distance/duration trade-off ---
    min_alt_distance = min(a.distance_km for a in alts)
    if rec.distance_km > min_alt_distance * 1.05:
        # Recommended is longer — acknowledge the trade-off
        extra_km = round(rec.distance_km - min_alt_distance, 1)
        factors.append(RecommendationFactor(
            category="distance_tradeoff",
            short=f"{extra_km} km longer but significantly safer",
            detail=f"{rec.distance_km} km vs shortest alternative {min_alt_distance} km",
            advantage_magnitude=0.15,
        ))
    elif rec.distance_km < min_alt_distance * 0.95:
        # Recommended is also shorter — bonus
        shorter_km = round(min_alt_distance - rec.distance_km, 1)
        factors.append(RecommendationFactor(
            category="distance_tradeoff",
            short=f"Also {shorter_km} km shorter",
            detail=f"{rec.distance_km} km vs longest alternative {max(a.distance_km for a in alts)} km",
            advantage_magnitude=0.25,
        ))

    # --- 7. Women's safety infrastructure ---
    if rec.women_safety_factors is not None:
        wsf_rec = rec.women_safety_factors
        for alt in alts:
            if alt.women_safety_factors is None:
                continue
            wsf_alt = alt.women_safety_factors
            police_diff = wsf_rec.police_stations_nearby - wsf_alt.police_stations_nearby
            hospital_diff = wsf_rec.hospitals_nearby - wsf_alt.hospitals_nearby
            report_diff = wsf_alt.community_reports_nearby - wsf_rec.community_reports_nearby

            parts = []
            if police_diff > 0:
                parts.append(f"{police_diff} more police station{'s' if police_diff != 1 else ''}")
            if hospital_diff > 0:
                parts.append(f"{hospital_diff} more hospital{'s' if hospital_diff != 1 else ''}")
            if report_diff > 0:
                parts.append(f"{report_diff} fewer safety report{'s' if report_diff != 1 else ''}")

            if parts:
                factors.append(RecommendationFactor(
                    category="infrastructure",
                    short=parts[0],
                    detail=", ".join(parts),
                    advantage_magnitude=0.5,
                ))
                break  # only add one infra factor

    # Sort factors by magnitude descending
    factors.sort(key=lambda f: f.advantage_magnitude, reverse=True)

    # Build score comparison string
    score_parts = [f"{r.safety_score}" for r in routes]
    score_comparison = "Score: " + " vs ".join(score_parts)

    # Close call detection
    close_call = abs(score_delta) <= 5
    close_call_note: Optional[str] = None

    if close_call and factors:
        # Find the top non-score factor for qualitative tiebreaker
        non_score_factors = [f for f in factors if f.category != "score"]
        if non_score_factors:
            close_call_note = f"Scores are nearly tied \u2014 recommended because it has {non_score_factors[0].short.lower()}"
        else:
            close_call_note = "Scores are very close \u2014 marginally lower accident density per kilometer"

    # Build headline
    headline = _build_headline(factors, close_call, rec, alts)

    return RecommendationExplanation(
        headline=headline,
        factors=factors[:5],  # cap at 5
        score_comparison=score_comparison,
        close_call=close_call,
        close_call_note=close_call_note,
    )


def _build_headline(
    factors: List[RecommendationFactor],
    close_call: bool,
    rec: ScoredRoute,
    alts: List[ScoredRoute],
) -> str:
    """Synthesize a natural one-line headline from top factors."""
    if not factors:
        # Identical routes
        return "Routes are equivalent in safety"

    top = factors[0]

    # Find a second factor worth mentioning
    second = factors[1] if len(factors) > 1 and factors[1].advantage_magnitude >= 0.3 else None

    prefix = "Marginally safer: " if close_call else ""

    if second and second.category != top.category:
        headline = f"{top.short} and {second.short.lower()}"
    else:
        headline = top.short

    # Capitalize first letter
    headline = headline[0].upper() + headline[1:]

    return prefix + headline
