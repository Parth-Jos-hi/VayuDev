from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.schemas.scoring import ConfidenceLevel, EstimateMethod, EvidenceStatus
from app.services.scoring.aggregation import POLLUTANTS, Observation, aggregate_pollutant, analytical_horizon
from app.services.scoring.confidence import environmental_confidence
from app.services.scoring.spatial_estimation import StationMatch, estimate_pollutant, station_groups


NOW = datetime(2026, 11, 30, 12, 15, tzinfo=timezone.utc)
HORIZON = analytical_horizon(NOW)
HOUR = timedelta(hours=1)
SENSOR = UUID(int=1)
CONFIG = settings.model_copy(update={
    "air_quality_freshness_seconds": 3600,
    "scoring_medium_confidence": 0.5,
    "scoring_high_confidence": 0.8,
    "scoring_pm25_disagreement_ug_m3": 50,
    "scoring_min_period_overlap": 0.5,
})


def measurement(hour, value=30, *, minutes=60, offset=0, unit="ug/m3", kind="hourly", quality="valid"):
    start = HORIZON.start + hour * HOUR + timedelta(minutes=offset)
    return Observation(value, unit, start, start + timedelta(minutes=minutes), kind, quality)


def average(pollutant, rows, previous=None):
    return aggregate_pollutant(
        pollutant, {SENSOR: rows}, {SENSOR: previous} if previous else {}, HORIZON, NOW, CONFIG,
    )


def test_confidence_limits_single_source_and_stale_data():
    station = UUID(int=8)
    matches = [StationMatch(station, "openaq", 20)]
    base = [measurement(i) for i in range(24)]
    values = {station: {pollutant: average(pollutant, base if pollutant == "pm25" else [])
                       for pollutant in POLLUTANTS}}
    estimates = [
        estimate_pollutant(pollutant, matches, values, {station: station}, CONFIG)
        for pollutant in POLLUTANTS
    ]
    confidence = environmental_confidence(estimates, NOW, 5000, CONFIG)
    assert confidence.level == ConfidenceLevel.LOW
    assert confidence.factors.pollutant_completeness == 1 / 8
    values[station]["pm25"] = average("pm25", base + [measurement(10, 100, minutes=30)])
    estimates[0] = estimate_pollutant("pm25", matches, values, {station: station}, CONFIG)
    conflict = environmental_confidence(estimates, NOW, 5000, CONFIG)
    assert conflict.factors.quality == pytest.approx(23.5 / 24)
    assert "Conflicting measurements reduced usable PM2.5 coverage." in conflict.limitations
    values[station]["pm25"] = average("pm25", base[:-2])
    estimates[0] = estimate_pollutant("pm25", matches, values, {station: station}, CONFIG)
    assert environmental_confidence(estimates, NOW, 5000, CONFIG).level == ConfidenceLevel.INSUFFICIENT


def station_estimates(concentrations=(30, 30, 30), *, distance=500, hours=24, last_hour=24,
                      additional_pollutant=False, use_idw=False, colocated=False):
    matches = [StationMatch(UUID(int=i), "openaq", distance) for i in range(1, len(concentrations) + 1)]
    periods = range(last_hour - hours, last_hour)
    values = {
        match.station_id: {"pm25": average("pm25", [measurement(i, value) for i in periods])}
        for match, value in zip(matches, concentrations, strict=True)
    }
    pairs = [(matches[0].station_id, matches[1].station_id)] if colocated else []
    groups = station_groups(values, pairs)
    estimates = [estimate_pollutant("pm25", matches, values, groups, CONFIG, use_idw=use_idw)]
    if additional_pollutant:
        for readings in values.values():
            readings["no2"] = average("no2", [measurement(i, 40) for i in periods])
        estimates.append(estimate_pollutant("no2", matches, values, groups, CONFIG))
    return estimates


@pytest.mark.parametrize("medium,high,expected", [
    (0.5, 0.796875, ConfidenceLevel.HIGH),
    (0.5, 0.796876, ConfidenceLevel.MEDIUM),
    (0.796875, 0.9, ConfidenceLevel.MEDIUM),
    (0.796876, 0.9, ConfidenceLevel.LOW),
])
def test_configured_confidence_thresholds_include_exact_boundaries(medium, high, expected):
    config = CONFIG.model_copy(update={"scoring_medium_confidence": medium, "scoring_high_confidence": high})
    result = environmental_confidence(station_estimates(), NOW, 1000, config)
    assert result.score == pytest.approx(0.796875)
    assert result.level == expected
    assert result.factors.model_dump() == {
        "station_count": 1, "distance": 0.5, "freshness": 1, "quality": 1,
        "temporal_coverage": 1, "pollutant_completeness": 0.125, "method": 0.75, "agreement": 1,
    }


@pytest.mark.parametrize("before,after,factor,expected_gain", [
    ({"distance": 750}, {"distance": 250}, "distance", 0.5),
    ({"hours": 16, "last_hour": 23}, {"hours": 16}, "freshness", 1),
    ({"hours": 16}, {"hours": 24}, "temporal_coverage", 1 / 3),
    ({}, {"additional_pollutant": True}, "pollutant_completeness", 1 / 8),
    ({"concentrations": (30, 30)}, {}, "station_count", 1 / 3),
])
def test_improving_one_evidence_factor_increases_confidence(before, after, factor, expected_gain):
    starting = environmental_confidence(station_estimates(**before), NOW, 1000, CONFIG)
    improved = environmental_confidence(station_estimates(**after), NOW, 1000, CONFIG)
    starting_factors = starting.factors.model_dump()
    improved_factors = improved.factors.model_dump()
    assert improved_factors.pop(factor) - starting_factors.pop(factor) == pytest.approx(expected_gain)
    assert improved_factors == starting_factors
    assert improved.score - starting.score == pytest.approx(expected_gain / 8)


def test_material_station_disagreement_reduces_confidence_at_the_cutoff():
    below = environmental_confidence(station_estimates((30, 79, 30)), NOW, 1000, CONFIG)
    at = environmental_confidence(station_estimates((30, 80, 30)), NOW, 1000, CONFIG)
    assert below.factors.agreement == pytest.approx(0.02)
    assert below.level == ConfidenceLevel.MEDIUM
    assert at.factors.agreement == 0
    assert at.level == ConfidenceLevel.LOW
    assert any("materially different" in item for item in at.limitations)


def test_duplicate_station_records_cap_confidence_at_low():
    result = environmental_confidence(station_estimates((30, 30), colocated=True), NOW, 1000, CONFIG)
    assert result.level == ConfidenceLevel.LOW
    assert result.factors.station_count == pytest.approx(1 / 3)
    assert "Co-located station records count as one source of evidence." in result.limitations


def test_spatial_method_factor_and_experimental_idw_limitation():
    colocated = environmental_confidence(station_estimates(distance=0), NOW, 1000, CONFIG)
    idw_estimates = station_estimates(use_idw=True)
    assert idw_estimates[0].method == EstimateMethod.IDW
    idw = environmental_confidence(idw_estimates, NOW, 1000, CONFIG)
    assert colocated.factors.method == 1
    assert idw.factors.method == 0.75
    assert "Inverse distance weighting is experimental." in idw.limitations


@pytest.mark.parametrize("observed_hours,status", [
    (0, EvidenceStatus.MISSING), (1, EvidenceStatus.INSUFFICIENT_COVERAGE),
])
def test_missing_or_partial_evidence_has_no_confidence_score(observed_hours, status):
    estimates = station_estimates(hours=observed_hours)
    assert estimates[0].status == status
    result = environmental_confidence(estimates, NOW, 1000, CONFIG)
    assert result.level == ConfidenceLevel.INSUFFICIENT
    assert result.score is None and result.factors is None
    assert result.limitations


@pytest.mark.parametrize("overrides", [
    {"scoring_medium_confidence": 0.5, "scoring_high_confidence": 0.5},
    {"scoring_medium_confidence": 0},
    {"scoring_high_confidence": 1.01},
    {"scoring_pm25_disagreement_ug_m3": 0},
])
def test_confidence_configuration_rejects_invalid_thresholds(overrides):
    with pytest.raises(ValidationError):
        Settings(**overrides)
