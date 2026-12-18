from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import create_autospec
from uuid import UUID

import pytest

from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.schemas.scoring import AQIStatus, ConfidenceLevel, EvidenceStatus, RecommendationQuery
from app.services.recommendation_service import recommend_venues, venue_suitability


AS_OF = datetime(2026, 11, 30, 12, 15, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
STATION_ID = UUID(int=20)
SENSOR_ID = UUID(int=21)


def venue_row(number, distance=100, *, access="explicitly_permitted", verification="verified"):
    return SimpleNamespace(
        id=UUID(int=number), name=f"Library {number}", category="library",
        latitude=28.6, longitude=77.2, distance_m=distance, access_type=access,
        verification_status=verification, public_access_verified="yes", wheelchair="limited",
    )


@pytest.fixture
def repositories():
    venues = create_autospec(VenueReads, instance=True, spec_set=True)
    air = create_autospec(AirQualityReads, instance=True, spec_set=True)
    venues.recommendation_candidates.return_value = []
    air.scoring_station_matches.return_value = []
    air.colocated_station_pairs.return_value = []
    air.scoring_history.return_value = []
    air.last_scoring_observations_before.return_value = []
    return venues, air


@pytest.fixture
def query():
    return RecommendationQuery(
        latitude=28.6, longitude=77.2, category="library",
        radius_m=1500, station_radius_m=1200, limit=1, as_of=AS_OF,
    )


def test_recommendation_batches_shared_station_evidence_and_scores_before_limiting(repositories, query):
    venues, air = repositories
    far, near, restricted = venue_row(1, 1100), venue_row(2, 100), venue_row(3, access="restricted")
    venues.recommendation_candidates.return_value = [far, near, restricted]
    air.scoring_station_matches.return_value = [
        (far.id, STATION_ID, "openaq", 250), (near.id, STATION_ID, "openaq", 150),
    ]
    air.scoring_history.return_value = [
        SimpleNamespace(
            station_id=STATION_ID, pollutant="pm25", sensor_id=SENSOR_ID,
            period_start=AS_OF - (hour + 1) * HOUR, period_end=AS_OF - hour * HOUR,
            value=30.0, unit="µg/m³", aggregation_type="hourly", quality_status="valid",
        )
        for hour in range(24)
    ]

    result = recommend_venues(venues, air, query)

    venues.recommendation_candidates.assert_called_once_with(query)
    air.scoring_station_matches.assert_called_once_with([far.id, near.id], 1200)
    air.scoring_history.assert_called_once_with({STATION_ID}, AS_OF - 24 * HOUR, AS_OF)
    air.last_scoring_observations_before.assert_called_once_with({STATION_ID}, AS_OF - 24 * HOUR)
    assert result.status == "available"
    assert (result.eligible_count, result.excluded_count, result.unscored_count) == (2, 1, 0)
    best, = result.recommendations
    assert (best.venue_id, best.rank, best.as_of, result.as_of) == (near.id, 1, AS_OF, AS_OF)
    assert best.environment.horizon.end == AS_OF
    assert best.environment.aqi.status == AQIStatus.INSUFFICIENT_DATA
    assert best.environment.confidence.level == ConfidenceLevel.LOW
    assert best.components.environment.factor == pytest.approx(0.9)
    assert best.environment.estimates[0].evidence[0].average.sensor_id == SENSOR_ID
    assert any("share this PM2.5 evidence" in explanation for explanation in best.explanations)


@pytest.mark.parametrize("has_candidates", [False, True])
def test_empty_or_excluded_candidates_request_no_station_ids(repositories, query, has_candidates):
    venues, air = repositories
    if has_candidates:
        venues.recommendation_candidates.return_value = [venue_row(1, verification="rejected")]

    result = recommend_venues(venues, air, query)

    assert result.status == "no_eligible_venues"
    assert result.eligible_count == 0
    assert result.excluded_count == int(has_candidates)
    assert result.recommendations == [] and result.provisional_candidates == [] and result.unscored_candidates == []
    air.scoring_station_matches.assert_called_once_with([], query.station_radius_m)
    air.scoring_history.assert_called_once_with(set(), AS_OF - 24 * HOUR, AS_OF)


@pytest.mark.parametrize("has_station", [False, True])
def test_missing_stations_or_observations_leave_eligible_candidates_unscored(repositories, query, has_station):
    venues, air = repositories
    venue = venue_row(1)
    venues.recommendation_candidates.return_value = [venue]
    if has_station:
        air.scoring_station_matches.return_value = [(venue.id, STATION_ID, "openaq", 100)]

    result = recommend_venues(venues, air, query)

    assert result.status == "insufficient_evidence"
    assert result.recommendations == [] and result.unscored_count == 1
    unscored, = result.unscored_candidates
    assert unscored.venue_id == venue.id
    assert unscored.score is None and unscored.components.environment.factor is None
    assert unscored.environment.estimates[0].status == EvidenceStatus.MISSING
    air.scoring_history.assert_called_once_with(
        {STATION_ID} if has_station else set(), AS_OF - 24 * HOUR, AS_OF,
    )


def test_repository_failure_propagates_without_becoming_an_empty_recommendation(repositories, query):
    venues, air = repositories
    venues.recommendation_candidates.return_value = [venue_row(1)]
    air.scoring_history.side_effect = RuntimeError("measurement query failed")

    with pytest.raises(RuntimeError, match="measurement query failed"):
        recommend_venues(venues, air, query)

    air.last_scoring_observations_before.assert_not_called()


def test_single_venue_lookup_passes_query_and_preserves_venue_metadata(repositories, query):
    venues, air = repositories
    venue = venue_row(1)
    venues.scoring_venue.return_value = venue

    result = venue_suitability(venues, air, venue.id, query)

    venues.scoring_venue.assert_called_once_with(venue.id, query)
    venues.recommendation_candidates.assert_not_called()
    air.scoring_station_matches.assert_called_once_with([venue.id], 1200)
    assert (result.venue_id, result.wheelchair, result.as_of) == (venue.id, "limited", AS_OF)
    assert result.environment.confidence.level == ConfidenceLevel.INSUFFICIENT


def test_missing_venue_lookup_stops_before_reading_environmental_evidence(repositories, query):
    venues, air = repositories
    venues.scoring_venue.return_value = None

    with pytest.raises(LookupError, match="Venue not found"):
        venue_suitability(venues, air, UUID(int=99), query)

    air.scoring_station_matches.assert_not_called()
    air.scoring_history.assert_not_called()
