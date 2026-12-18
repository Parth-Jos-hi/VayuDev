from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.schemas.geospatial import NearbyVenue
from app.schemas.scoring import (
    AQIResult, AQIStatus, ConfidenceLevel, EligibilityStatus, EnvironmentalConfidence,
    EstimateMethod, EvidenceStatus, MeasurementWindow, SpatialPollutantEstimate, VenueEnvironment,
)
from app.services.scoring.suitability import score_venue, venue_eligibility


AS_OF = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
VENUE_ID = UUID(int=1)
CONFIG = settings.model_copy(update={
    "scoring_distance_scale_m": 5000,
    "scoring_environment_weight": 0.50,
    "scoring_distance_weight": 0.25,
    "scoring_access_weight": 0.15,
    "scoring_verification_weight": 0.10,
})


def nearby_venue(**overrides):
    fields = {
        "id": VENUE_ID, "name": "Library", "category": "library",
        "latitude": 28.6, "longitude": 77.2, "distance_m": 1500,
        "access_type": "explicitly_permitted", "verification_status": "verified",
        "public_access_verified": "yes",
    }
    return NearbyVenue(**(fields | overrides))


def venue_environment(concentration=45, status=EvidenceStatus.AVAILABLE):
    available = status == EvidenceStatus.AVAILABLE
    return VenueEnvironment(
        horizon=MeasurementWindow(start=AS_OF - timedelta(days=1), end=AS_OF),
        station_radius_m=5000,
        estimates=[SpatialPollutantEstimate(
            pollutant="pm25", status=status, concentration=concentration, unit="µg/m³",
            method=EstimateMethod.NEAREST if available else None,
        )],
        aqi=AQIResult(status=AQIStatus.INSUFFICIENT_DATA),
        confidence=EnvironmentalConfidence(
            level=ConfidenceLevel.LOW if available else ConfidenceLevel.INSUFFICIENT,
            limitations=["Limited station evidence."],
        ),
        limitations=["Outdoor estimate."],
    )


def evaluate(venue, environment, config=CONFIG):
    eligibility = venue_eligibility(
        venue.access_type, venue.verification_status, venue.public_access_verified, has_location=True,
    )
    return score_venue(venue.id, venue, None, eligibility, environment, AS_OF, config)


@pytest.mark.parametrize("access,verification,public,location,status,reason", [
    ("restricted", "verified", "yes", True, EligibilityStatus.EXCLUDED, "restricted_access"),
    ("explicitly_permitted", "rejected", "yes", True, EligibilityStatus.EXCLUDED, "rejected_verification"),
    ("explicitly_permitted", "verified", "no", True, EligibilityStatus.EXCLUDED, "public_access_denied"),
    ("explicitly_permitted", "verified", "yes", False, EligibilityStatus.EXCLUDED, "location_unavailable"),
    ("unknown", "verified", "unknown", True, EligibilityStatus.PROVISIONAL, "access_classification_unknown"),
    ("conditional", "verified", "yes", True, EligibilityStatus.PROVISIONAL, "conditional_access"),
    ("explicitly_permitted", "pending", "yes", True, EligibilityStatus.PROVISIONAL, "verification_pending"),
    ("unknown", "verified", "yes", True, EligibilityStatus.VERIFIED, None),
])
def test_eligibility_precedes_scoring(access, verification, public, location, status, reason):
    decision = venue_eligibility(access, verification, public, has_location=location)
    assert decision.status == status
    assert reason in decision.reasons if reason else not decision.reasons


def test_weighted_suitability_has_an_independent_component_breakdown():
    venue = nearby_venue(name=None)
    environment = venue_environment()
    score = evaluate(venue, environment)
    assert score.score == pytest.approx(85)
    assert score.eligibility.status == EligibilityStatus.VERIFIED
    assert score.venue.name is None
    assert score.wheelchair is None
    assert score.as_of == AS_OF
    assert score.limitations == ["Outdoor estimate.", "Limited station evidence."]
    expected = {
        "environment": {"factor": 0.85, "weight": 0.50, "points": 42.5},
        "distance": {"factor": 0.70, "weight": 0.25, "points": 17.5},
        "access": {"factor": 1.0, "weight": 0.15, "points": 15.0},
        "verification": {"factor": 1.0, "weight": 0.10, "points": 10.0},
    }
    for name, component in score.components.model_dump().items():
        assert component == pytest.approx(expected[name])
    assert evaluate(venue, environment) == score


def test_suitability_uses_configured_weights():
    config = Settings(
        scoring_distance_scale_m=5000, scoring_environment_weight=0.20,
        scoring_distance_weight=0.50, scoring_access_weight=0.20, scoring_verification_weight=0.10,
    )
    score = evaluate(nearby_venue(), venue_environment(), config)
    assert score.components.environment.points == pytest.approx(17)
    assert score.components.distance.points == pytest.approx(35)
    assert score.score == pytest.approx(82)


@pytest.mark.parametrize("access,verification,public,access_points,verification_points", [
    ("unknown", "pending", "unknown", 0, 0),
    ("explicitly_permitted", "pending", "unknown", 11.25, 0),
    ("conditional", "verified", "yes", 7.5, 10),
    ("unknown", "verified", "unknown", 0, 10),
])
def test_provisional_access_and_verification_have_separate_components(
    access, verification, public, access_points, verification_points,
):
    venue = nearby_venue(
        access_type=access, verification_status=verification, public_access_verified=public,
    )
    score = evaluate(venue, venue_environment())
    assert score.eligibility.status == EligibilityStatus.PROVISIONAL
    assert score.components.access.points == pytest.approx(access_points)
    assert score.components.verification.points == pytest.approx(verification_points)
    assert score.score == pytest.approx(60 + access_points + verification_points)


def test_eligibility_exclusions_override_ideal_scoring_inputs():
    venue = nearby_venue(
        access_type="restricted", verification_status="rejected", public_access_verified="no", distance_m=0,
    )
    score = evaluate(venue, venue_environment(concentration=0))
    assert score.eligibility.status == EligibilityStatus.EXCLUDED
    assert score.eligibility.reasons == ["restricted_access", "rejected_verification", "public_access_denied"]
    assert score.score is None and score.components is None


def test_missing_location_is_excluded_even_without_a_venue_object():
    eligibility = venue_eligibility("explicitly_permitted", "verified", "yes", has_location=False)
    result = score_venue(VENUE_ID, None, None, eligibility, None, AS_OF, CONFIG)
    assert result.eligibility.reasons == ["location_unavailable"]
    assert result.venue is None and result.score is None and result.components is None


@pytest.mark.parametrize("status,concentration", [
    (EvidenceStatus.MISSING, None),
    (EvidenceStatus.STALE, 0),
    (EvidenceStatus.INSUFFICIENT_COVERAGE, None),
])
def test_unavailable_environment_leaves_total_unscored(status, concentration):
    score = evaluate(nearby_venue(), venue_environment(concentration, status))
    assert score.eligibility.status == EligibilityStatus.VERIFIED
    assert score.score is None
    assert score.components.environment.factor is None and score.components.environment.points is None
    assert score.components.environment.weight == 0.50
    assert score.components.distance.points == pytest.approx(17.5)
    assert any("fresh PM2.5" in explanation for explanation in score.explanations)


@pytest.mark.parametrize("distance,expected_points", [(0, 25), (5000, 0), (9000, 0)])
def test_distance_contribution_is_bounded(distance, expected_points):
    score = evaluate(nearby_venue(distance_m=distance), venue_environment())
    assert score.components.distance.points == pytest.approx(expected_points)


def test_suitability_can_reach_the_two_score_limits():
    best = evaluate(nearby_venue(distance_m=0), venue_environment(concentration=0))
    worst = evaluate(
        nearby_venue(distance_m=5000, access_type="unknown",
                     verification_status="pending", public_access_verified="unknown"),
        venue_environment(concentration=251),
    )
    assert best.score == 100
    assert worst.components.environment.factor == 0
    assert worst.score == 0


@pytest.mark.parametrize("distance", [-1, float("nan")])
def test_venue_input_rejects_invalid_distances(distance):
    with pytest.raises(ValidationError) as error:
        nearby_venue(distance_m=distance)
    assert error.value.errors()[0]["loc"] == ("distance_m",)
