from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.scoring import EstimateMethod, EvidenceStatus, VenueScoreQuery
from app.services.scoring.aggregation import Observation, aggregate_pollutant, analytical_horizon
from app.services.scoring.spatial_estimation import StationMatch, estimate_pollutant, station_groups


NOW = datetime(2026, 11, 30, 12, 15, tzinfo=timezone.utc)
HORIZON = analytical_horizon(NOW)
HOUR = timedelta(hours=1)
SENSOR = UUID(int=1)
CONFIG = settings.model_copy(update={
    "air_quality_freshness_seconds": 3600,
    "scoring_idw_power": 2,
    "scoring_min_period_overlap": 0.5,
})


def measurement(hour, value=30, *, minutes=60, offset=0, unit="ug/m3", kind="hourly", quality="valid"):
    start = HORIZON.start + hour * HOUR + timedelta(minutes=offset)
    return Observation(value, unit, start, start + timedelta(minutes=minutes), kind, quality)


def average(pollutant, rows, previous=None):
    return aggregate_pollutant(
        pollutant, {SENSOR: rows}, {SENSOR: previous} if previous else {}, HORIZON, NOW, CONFIG,
    )


def test_spatial_estimate_groups_aliases_compares_intervals_and_supports_idw():
    first, alias, other = [UUID(int=i) for i in (1, 2, 3)]
    matches = [StationMatch(first, "openaq", 100), StationMatch(alias, "cpcb", 110),
               StationMatch(other, "openaq", 200)]
    values = {
        station: {"pm25": average("pm25", [measurement(i, value) for i in range(24)])}
        for station, value in ((first, 20), (alias, 40), (other, 80))
    }
    groups = station_groups(values, [(first, alias)])
    closest = estimate_pollutant("pm25", matches, values, groups, CONFIG)
    assert (closest.concentration, closest.independent_station_count) == (20, 2)
    assert closest.evidence[0].colocated_station_ids == [alias]
    idw = estimate_pollutant("pm25", matches, values, groups, CONFIG, use_idw=True)
    assert idw.method == EstimateMethod.IDW
    assert idw.concentration == pytest.approx(32)
    assert all(item.contributes_to_estimate for item in idw.evidence)
    values[first]["pm25"] = average("pm25", [measurement(i, 20) for i in range(8, 24)])
    exact = estimate_pollutant(
        "pm25", [StationMatch(first, "openaq", 0), *matches[1:]], values, groups, CONFIG, use_idw=True,
    )
    assert (exact.method, exact.concentration) == (EstimateMethod.COLOCATED, 20)

    values[other]["pm25"] = average("pm25", [measurement(i, 80) for i in range(24)])
    config = CONFIG.model_copy(update={"scoring_min_period_overlap": 0.9})
    compared = estimate_pollutant("pm25", [matches[0], matches[2]], values, groups, config, use_idw=True)
    assert compared.independent_station_count == 1
    assert compared.evidence[1].overlap_with_primary == pytest.approx(2 / 3)
    assert compared.method == EstimateMethod.NEAREST


def test_equal_distances_use_equal_idw_weights_and_a_stable_nearest_station():
    first, second = UUID(int=1), UUID(int=2)
    matches = [StationMatch(second, "openaq", 100), StationMatch(first, "cpcb", 100)]
    values = {
        first: {"pm25": average("pm25", [measurement(i, 20) for i in range(24)])},
        second: {"pm25": average("pm25", [measurement(i, 80) for i in range(24)])},
    }
    groups = station_groups(values, [])
    nearest = estimate_pollutant("pm25", matches, values, groups, CONFIG)
    assert nearest.concentration == 20
    assert nearest.evidence[0].station_id == first
    assert nearest.evidence[0].source == "cpcb"
    idw = estimate_pollutant("pm25", matches, values, groups, CONFIG, use_idw=True)
    assert idw.method == EstimateMethod.IDW
    assert idw.concentration == pytest.approx(50)
    assert (idw.observed_min, idw.observed_max) == (20, 80)


def test_mixed_evidence_remains_in_the_same_order_when_matches_are_reversed():
    fresh, stale, partial = (UUID(int=i) for i in (1, 2, 3))
    matches = [
        StationMatch(fresh, "openaq", 300),
        StationMatch(stale, "cpcb", 200),
        StationMatch(partial, "openaq", 100),
    ]
    values = {
        fresh: {"pm25": average("pm25", [measurement(i, 35) for i in range(24)])},
        stale: {"pm25": average("pm25", [], NOW - 28 * HOUR)},
        partial: {"pm25": average("pm25", [measurement(23, 90)])},
    }
    groups = station_groups(values, [])
    result = estimate_pollutant("pm25", matches, values, groups, CONFIG, use_idw=True)
    reversed_result = estimate_pollutant("pm25", list(reversed(matches)), values, groups, CONFIG, use_idw=True)
    assert result == reversed_result
    assert (result.status, result.method, result.concentration) == (
        EvidenceStatus.AVAILABLE, EstimateMethod.NEAREST, 35,
    )
    assert result.independent_station_count == 1
    assert [item.station_id for item in result.evidence] == [fresh, partial, stale]
    assert [item.contributes_to_estimate for item in result.evidence] == [True, False, False]


@pytest.mark.parametrize("hours,prior_age,expected_status", [
    (0, None, EvidenceStatus.MISSING),
    (0, 28, EvidenceStatus.STALE),
    (1, None, EvidenceStatus.INSUFFICIENT_COVERAGE),
])
def test_unusable_evidence_does_not_produce_a_spatial_estimate(hours, prior_age, expected_status):
    station = UUID(int=1)
    prior = NOW - prior_age * HOUR if prior_age is not None else None
    values = {station: {"pm25": average("pm25", [measurement(23)] * hours, prior)}}
    result = estimate_pollutant(
        "pm25", [StationMatch(station, "openaq", 100)], values, {station: station}, CONFIG,
    )
    assert result.status == expected_status
    assert result.concentration is None and result.method is None
    assert result.independent_station_count == 0
    assert [item.average.status for item in result.evidence] == (
        [] if expected_status == EvidenceStatus.MISSING else [expected_status]
    )


def test_empty_station_matches_return_missing_evidence():
    result = estimate_pollutant("pm25", [], {}, {}, CONFIG, use_idw=True)
    assert result.status == EvidenceStatus.MISSING
    assert result.evidence == [] and result.concentration is None


@pytest.mark.parametrize("distance", [-1, float("nan"), float("inf")])
def test_invalid_distance_cannot_be_used_in_station_evidence(distance):
    station = UUID(int=1)
    values = {station: {"pm25": average("pm25", [measurement(i) for i in range(24)])}}
    with pytest.raises(ValidationError) as error:
        estimate_pollutant(
            "pm25", [StationMatch(station, "openaq", distance)], values, {station: station}, CONFIG,
        )
    assert error.value.errors()[0]["loc"] == ("distance_m",)


def test_venue_station_radius_respects_the_configured_search_limit():
    limit = settings.geospatial_max_station_radius_m
    assert VenueScoreQuery(latitude=28.6, longitude=77.2, station_radius_m=limit).station_radius_m == limit
    with pytest.raises(ValidationError) as error:
        VenueScoreQuery(latitude=28.6, longitude=77.2, station_radius_m=limit + 1)
    assert error.value.errors()[0]["loc"] == ("station_radius_m",)
