from datetime import datetime, timedelta, timezone
from itertools import permutations
from uuid import UUID

import pytest

from app.schemas.geospatial import NearbyVenue
from app.schemas.scoring import (
    AQIResult, AQIStatus, ConfidenceLevel, EligibilityStatus, EnvironmentalConfidence,
    EstimateMethod, EvidenceStatus, MeasurementWindow, PollutantAverage, ScoreComponent,
    ScoreComponents, SpatialPollutantEstimate, StationEvidence, VenueEligibility,
    VenueEnvironment, VenueScoreResponse,
)
from app.services.scoring.ranking import rank_recommendations


AS_OF = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
HORIZON = MeasurementWindow(start=AS_OF - timedelta(hours=24), end=AS_OF)
SHARED_MESSAGE = "Other candidates share this PM2.5 evidence and receive the same environmental factor."


def candidate(number, score, *, distance=100, status=EligibilityStatus.VERIFIED,
              station_ids=None, factor=0.90, method=EstimateMethod.NEAREST):
    venue_id = UUID(int=number)
    station_ids = (number,) if station_ids is None else station_ids
    evidence = [
        StationEvidence(
            station_id=UUID(int=station_id), source="openaq", distance_m=200,
            contributes_to_estimate=True, colocated_station_ids=[],
            average=PollutantAverage(
                pollutant="pm25", status=EvidenceStatus.AVAILABLE, unit="µg/m³", window=HORIZON,
                sensor_id=UUID(int=1000 + station_id), concentration=30,
            ),
        )
        for station_id in station_ids
    ] if score is not None else []
    components = None
    if score is not None:
        components = ScoreComponents(
            environment=ScoreComponent(factor=factor, weight=0.50, points=50 * factor),
            distance=ScoreComponent(factor=0.8, weight=0.25, points=20),
            access=ScoreComponent(factor=1, weight=0.15, points=15),
            verification=ScoreComponent(factor=1, weight=0.10, points=10),
        )
    return VenueScoreResponse(
        venue_id=venue_id,
        venue=NearbyVenue(
            id=venue_id, name=f"Library {number}", category="library", latitude=28.6, longitude=77.2,
            distance_m=distance, access_type="explicitly_permitted",
            verification_status="pending" if status == EligibilityStatus.PROVISIONAL else "verified",
            public_access_verified="yes",
        ),
        wheelchair=None, as_of=AS_OF, eligibility=VenueEligibility(status=status), score=score,
        components=components, explanations=["Outdoor PM2.5 informed this score."],
        limitations=["Outdoor estimate."],
        environment=VenueEnvironment(
            horizon=HORIZON, station_radius_m=5000, limitations=["Outdoor estimate."],
            confidence=EnvironmentalConfidence(level=ConfidenceLevel.LOW),
            aqi=AQIResult(status=AQIStatus.INSUFFICIENT_DATA),
            estimates=[SpatialPollutantEstimate(
                pollutant="pm25", status=EvidenceStatus.AVAILABLE if score is not None else EvidenceStatus.MISSING,
                unit="µg/m³", method=method if score is not None else None,
                concentration=30 if score is not None else None, evidence=evidence,
            )],
        ),
    )


def test_rank_uses_score_then_distance_then_uuid_for_every_input_order():
    venues = [
        candidate(4, 95, distance=1000), candidate(3, 90, distance=50),
        candidate(2, 90, distance=10), candidate(1, 90, distance=10),
    ]
    expected = [(4, 1), (1, 2), (2, 3), (3, 4)]
    for order in permutations(venues):
        ranked = rank_recommendations(list(order), limit=4, as_of=AS_OF)
        assert [(item.venue_id.int, item.rank) for item in ranked.recommendations] == expected


def test_top_k_is_applied_after_ranking_each_group_and_preserves_counts():
    venues = [
        candidate(1, 60, distance=20),
        candidate(2, 69, status=EligibilityStatus.PROVISIONAL),
        candidate(3, 100, status=EligibilityStatus.EXCLUDED),
        candidate(4, None, distance=15, status=EligibilityStatus.PROVISIONAL),
        candidate(5, 92, distance=1000),
        candidate(6, 80, status=EligibilityStatus.PROVISIONAL),
        candidate(7, None, distance=500),
    ]
    result = rank_recommendations(venues, limit=1, as_of=AS_OF)
    assert result.status == "available"
    assert [(item.venue_id.int, item.rank) for item in result.recommendations] == [(5, 1)]
    assert [(item.venue_id.int, item.rank) for item in result.provisional_candidates] == [(6, 1)]
    assert [item.venue_id.int for item in result.unscored_candidates] == [7]
    assert (result.eligible_count, result.excluded_count, result.unscored_count) == (6, 1, 2)


@pytest.mark.parametrize("scores,statuses,expected", [
    ([], [], "no_eligible_venues"),
    ([100], [EligibilityStatus.EXCLUDED], "no_eligible_venues"),
    ([None], [EligibilityStatus.VERIFIED], "insufficient_evidence"),
    ([0], [EligibilityStatus.PROVISIONAL], "provisional_only"),
    ([0], [EligibilityStatus.VERIFIED], "available"),
])
def test_result_status_covers_empty_unscored_and_single_candidate_rankings(scores, statuses, expected):
    venues = [
        candidate(number, score, status=status)
        for number, (score, status) in enumerate(zip(scores, statuses, strict=True), start=1)
    ]
    result = rank_recommendations(venues, limit=2, as_of=AS_OF)
    assert result.status == expected and result.as_of == AS_OF
    assert len(result.recommendations) == (1 if expected == "available" else 0)
    assert len(result.provisional_candidates) == (1 if expected == "provisional_only" else 0)
    assert len(result.unscored_candidates) == (1 if expected == "insufficient_evidence" else 0)


def test_shared_station_explanation_preserves_score_evidence_and_limitations():
    best = candidate(2, 91, station_ids=(12,))
    other = candidate(1, 86, station_ids=(12,))
    result = rank_recommendations([other, best], limit=1, as_of=AS_OF)
    recommendation, = result.recommendations
    assert recommendation.explanations == best.explanations + [SHARED_MESSAGE]
    assert recommendation.environment == best.environment
    assert recommendation.components == best.components
    assert recommendation.limitations == best.limitations
    assert SHARED_MESSAGE not in best.explanations


@pytest.mark.parametrize("same_stations,factors", [
    (True, (0.90, 0.80)),
    (False, (0.90, 0.90)),
])
def test_different_idw_factors_or_readings_do_not_claim_equal_environment(same_stations, factors):
    first = candidate(1, 90, station_ids=(12, 13), factor=factors[0], method=EstimateMethod.IDW)
    second = candidate(
        2, 88, station_ids=(12, 13) if same_stations else (12, 14), factor=factors[1],
        method=EstimateMethod.IDW,
    )
    result = rank_recommendations([first, second], limit=2, as_of=AS_OF)
    assert [item.explanations for item in result.recommendations] == [first.explanations, second.explanations]
