from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.schemas.scoring import AQICategory, AQIStatus, ConfidenceLevel, EligibilityStatus, EstimateMethod, EvidenceStatus
from app.services.scoring.aggregation import (
    POLLUTANTS, Observation, aggregate_pollutant, analytical_horizon,
)
from app.services.scoring.aqi import BREAKPOINTS, overall_aqi, pollutant_sub_index
from app.services.scoring.confidence import environmental_confidence
from app.services.scoring.spatial_estimation import StationMatch, estimate_pollutant, station_groups
from app.services.scoring.suitability import venue_eligibility


NOW = datetime(2026, 11, 30, 12, 15, tzinfo=timezone.utc)
HORIZON = analytical_horizon(NOW)
HOUR = timedelta(hours=1)
SENSOR = UUID(int=1)


def measurement(hour, value=30, *, minutes=60, offset=0, unit="ug/m3", kind="hourly", quality="valid"):
    start = HORIZON.start + hour * HOUR + timedelta(minutes=offset)
    return Observation(value, unit, start, start + timedelta(minutes=minutes), kind, quality)


def average(pollutant, rows, previous=None):
    return aggregate_pollutant(
        pollutant, {SENSOR: rows}, {SENSOR: previous} if previous else {}, HORIZON, NOW, settings,
    )


@pytest.mark.parametrize("field,value,error", [
    ("scoring_idw_power", float("inf"), "scoring_idw_power"),
    ("scoring_station_radius_m", True, "scoring_station_radius_m"),
    ("scoring_station_radius_m", 10**6, "SCORING_STATION_RADIUS_M"),
    ("scoring_recommendation_limit", 10**6, "SCORING_RECOMMENDATION_LIMIT"),
    ("scoring_medium_confidence", 0.9, "confidence thresholds"),
    ("scoring_access_weight", 0.1, "weights must sum to one"),
    ("scoring_eight_hour_coverage", 0, "scoring_eight_hour_coverage"),
])
def test_scoring_settings(field, value, error):
    with pytest.raises(ValidationError, match=error):
        Settings(**{field: value})


@pytest.mark.parametrize("pollutant", BREAKPOINTS)
def test_published_finite_breakpoint_anchors(pollutant):
    for (low, high), (index_low, index_high) in zip(
        BREAKPOINTS[pollutant], [(0, 50), (51, 100), (101, 200), (201, 300), (301, 400)],
    ):
        assert pollutant_sub_index(pollutant, float(low), EvidenceStatus.AVAILABLE).index == index_low
        assert pollutant_sub_index(pollutant, float(high), EvidenceStatus.AVAILABLE).index == index_high


@pytest.mark.parametrize("value,expected", [(30.49, 50), (30.5, 51), (45, 75), (150, 323), (250, 400)])
def test_pm25_uses_piecewise_interpolation_and_half_up(value, expected):
    assert pollutant_sub_index("pm25", value, EvidenceStatus.AVAILABLE).index == expected


def test_aqi_composition_dominance_severe_and_ozone():
    pm25 = pollutant_sub_index("pm25", 30, EvidenceStatus.AVAILABLE)
    pm10 = pollutant_sub_index("pm10", 50, EvidenceStatus.AVAILABLE)
    no2 = pollutant_sub_index("no2", 40, EvidenceStatus.AVAILABLE)
    co = pollutant_sub_index("co", 1, EvidenceStatus.AVAILABLE)
    so2 = pollutant_sub_index("so2", 80, EvidenceStatus.STALE)
    ozone = pollutant_sub_index("o3", 209, EvidenceStatus.AVAILABLE)
    severe = pollutant_sub_index("pm10", 430.001, EvidenceStatus.AVAILABLE)

    assert overall_aqi([pm25, pm10, so2]).status == AQIStatus.INSUFFICIENT_DATA
    assert overall_aqi([ozone, no2, co]).status == AQIStatus.INSUFFICIENT_DATA
    result = overall_aqi([no2, pm10, pm25])
    assert (result.index, result.dominant_pollutants) == (50, ["pm25", "pm10", "no2"])
    assert overall_aqi([no2, pm25, ozone]).status == AQIStatus.UNRESOLVED
    assert (ozone.index, ozone.lower_bound) == (None, 300)
    result = overall_aqi([no2, pm25, severe, ozone])
    assert (result.status, result.index, result.category) == (AQIStatus.CATEGORY_ONLY, None, AQICategory.SEVERE)
    assert result.dominant_pollutants == ["pm10"]
    assert overall_aqi([severe, no2]).category is None


def test_coverage_is_duration_weighted_and_resolves_overlap():
    rows = [measurement(i) for i in range(8, 24)]
    rows.extend([
        rows[0],  # Exact duplicate
        measurement(9, 999, minutes=15, kind="raw"),
        measurement(10, 300, minutes=15, offset=15),  # Conflicting hourly overlap
        measurement(7, 90, minutes=15, offset=45, kind="raw"),
        measurement(7, float("nan"), minutes=15, kind="raw"),
        measurement(6, 100, kind="daily"),
        measurement(5, 30, minutes=0),
        measurement(4, 30, quality="suspect"),
        measurement(3, 30, unit="mg/m3"),
        measurement(24, 30),
    ])
    result = average("pm25", list(reversed(rows)))
    assert result.average.status == EvidenceStatus.AVAILABLE
    assert result.average.covered_seconds == 16 * 3600
    assert result.average.concentration == pytest.approx(30 + 60 / 64)
    assert result.average.rejected_observation_count == 6
    assert result.average.conflicting_seconds == 15 * 60
    assert len(result.intervals) == 2
    assert average("pm25", rows[1:16]).average.status == EvidenceStatus.INSUFFICIENT_COVERAGE


def test_windows_clip_valid_start_edges_and_track_stale_evidence():
    rows = [measurement(i) for i in range(24)] + [measurement(-1, minutes=60, offset=30)]
    clipped = average("pm25", rows[1:]).average
    assert clipped.covered_seconds == 23.5 * 3600
    assert average("pm25", [measurement(i) for i in range(1, 21)]).average.status == EvidenceStatus.STALE
    previous = NOW - timedelta(hours=28)
    stored = average("pm25", [], previous).average
    assert (stored.status, stored.latest_observation_at, stored.concentration) == (EvidenceStatus.STALE, previous, None)
    relaxed = settings.model_copy(update={"air_quality_freshness_seconds": 48 * 3600})
    stored = aggregate_pollutant("pm25", {}, {SENSOR: previous}, HORIZON, NOW, relaxed).average
    assert stored.status == EvidenceStatus.INSUFFICIENT_COVERAGE
    with pytest.raises(ValueError, match="timezone"):
        analytical_horizon(NOW.replace(tzinfo=None))
    assert analytical_horizon(NOW.astimezone(timezone(timedelta(hours=5, minutes=30)))) == HORIZON


def test_hourly_observations_on_half_hour_boundaries_remain_fresh():
    as_of = datetime(2026, 11, 30, 8, 40, tzinfo=timezone.utc)
    latest = as_of - timedelta(minutes=10)
    rows = [
        Observation(30, "ug/m3", latest - (hour + 1) * HOUR, latest - hour * HOUR, "hourly", "valid")
        for hour in range(16)
    ]
    result = aggregate_pollutant("pm25", {SENSOR: rows}, {}, analytical_horizon(as_of), as_of, settings)
    assert result.average.status == EvidenceStatus.AVAILABLE
    assert result.average.latest_observation_at == latest
    assert result.average.covered_seconds == 16 * 3600


def test_ozone_uses_peak_rolling_eight_hour_mean_with_twenty_four_hour_gate():
    rows = [measurement(i, 100 if 4 <= i < 12 else 10) for i in range(24)]
    result = average("o3", rows).average
    assert (result.window.start, result.window.end) == (HORIZON.start + 4 * HOUR, HORIZON.start + 12 * HOUR)
    assert result.concentration == 100
    assert result.latest_observation_at == HORIZON.end
    assert average("o3", rows[8:]).average.status == EvidenceStatus.AVAILABLE
    assert average("o3", rows[9:]).average.status == EvidenceStatus.INSUFFICIENT_COVERAGE
    assert average("co", [measurement(i, 2, unit="mg/m3") for i in range(24)]).average.concentration == 2


def test_ozone_peak_uses_feed_boundaries_between_observations():
    as_of = HORIZON.end + timedelta(minutes=25)
    rows = [measurement(i, 120 if 8 <= i < 16 else 10) for i in range(24)]
    result = aggregate_pollutant("o3", {SENSOR: rows}, {}, analytical_horizon(as_of), as_of, settings)
    assert result.average.status == EvidenceStatus.AVAILABLE
    assert result.average.window.end == HORIZON.start + 16 * HOUR
    assert result.average.concentration == 120


def test_one_sensor_per_pollutant_and_current_data_take_precedence():
    other = UUID(int=2)
    combined = {SENSOR: [measurement(i) for i in range(2, 22)]}
    combined[other] = [measurement(i, 40) for i in range(8, 24)]
    selected = aggregate_pollutant("pm25", combined, {}, HORIZON, NOW, settings).average
    assert (selected.sensor_id, selected.status, selected.concentration) == (other, EvidenceStatus.AVAILABLE, 40)
    sparse = {SENSOR: [measurement(i) for i in range(14, 24)], other: [measurement(i) for i in range(5, 15)]}
    assert aggregate_pollutant(
        "pm25", sparse, {}, HORIZON, NOW, settings,
    ).average.status != EvidenceStatus.AVAILABLE
    combined[other] = [measurement(23, 40)]
    selected = aggregate_pollutant("pm25", combined, {}, HORIZON, NOW, settings).average
    assert (selected.sensor_id, selected.status) == (other, EvidenceStatus.INSUFFICIENT_COVERAGE)


def test_spatial_estimate_groups_aliases_compares_intervals_and_supports_idw():
    first, alias, other = [UUID(int=i) for i in (1, 2, 3)]
    matches = [StationMatch(first, "openaq", 100), StationMatch(alias, "cpcb", 110),
               StationMatch(other, "openaq", 200)]
    values = {
        station: {"pm25": average("pm25", [measurement(i, value) for i in range(24)])}
        for station, value in ((first, 20), (alias, 40), (other, 80))
    }
    groups = station_groups(values, [(first, alias)])
    closest = estimate_pollutant("pm25", matches, values, groups, settings)
    assert (closest.concentration, closest.independent_station_count) == (20, 2)
    assert closest.evidence[0].colocated_station_ids == [alias]
    idw = estimate_pollutant("pm25", matches, values, groups, settings, use_idw=True)
    assert idw.method == EstimateMethod.IDW
    assert idw.concentration == pytest.approx(32)
    assert all(item.contributes_to_estimate for item in idw.evidence)
    values[first]["pm25"] = average("pm25", [measurement(i, 20) for i in range(8, 24)])
    exact = estimate_pollutant(
        "pm25", [StationMatch(first, "openaq", 0), *matches[1:]], values, groups, settings, use_idw=True,
    )
    assert (exact.method, exact.concentration) == (EstimateMethod.COLOCATED, 20)

    values[other]["pm25"] = average("pm25", [measurement(i, 80) for i in range(24)])
    config = settings.model_copy(update={"scoring_min_period_overlap": 0.9})
    compared = estimate_pollutant("pm25", [matches[0], matches[2]], values, groups, config, use_idw=True)
    assert compared.independent_station_count == 1
    assert compared.evidence[1].overlap_with_primary == pytest.approx(2 / 3)
    assert compared.method == EstimateMethod.NEAREST


def test_confidence_limits_single_source_and_stale_data():
    station = UUID(int=8)
    matches = [StationMatch(station, "openaq", 20)]
    base = [measurement(i) for i in range(24)]
    values = {station: {pollutant: average(pollutant, base if pollutant == "pm25" else [])
                       for pollutant in POLLUTANTS}}
    estimates = [
        estimate_pollutant(pollutant, matches, values, {station: station}, settings)
        for pollutant in POLLUTANTS
    ]
    confidence = environmental_confidence(estimates, NOW, 5000, settings)
    assert confidence.level == ConfidenceLevel.LOW
    assert confidence.factors.pollutant_completeness == 1 / 8
    values[station]["pm25"] = average("pm25", base + [measurement(10, 100, minutes=30)])
    estimates[0] = estimate_pollutant("pm25", matches, values, {station: station}, settings)
    conflict = environmental_confidence(estimates, NOW, 5000, settings)
    assert conflict.factors.quality == pytest.approx(23.5 / 24)
    assert "Conflicting measurements reduced usable PM2.5 coverage." in conflict.limitations
    values[station]["pm25"] = average("pm25", base[:-2])
    estimates[0] = estimate_pollutant("pm25", matches, values, {station: station}, settings)
    assert environmental_confidence(estimates, NOW, 5000, settings).level == ConfidenceLevel.INSUFFICIENT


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
