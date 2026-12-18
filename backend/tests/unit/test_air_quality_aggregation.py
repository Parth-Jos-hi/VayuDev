from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from app.core.config import settings
from app.schemas.scoring import EvidenceStatus
from app.services.scoring.aggregation import Observation, aggregate_pollutant, analytical_horizon


NOW = datetime(2026, 11, 30, 12, 15, tzinfo=timezone.utc)
HORIZON = analytical_horizon(NOW)
HOUR = timedelta(hours=1)
SENSOR = UUID(int=1)
CONFIG = settings.model_copy(update={
    "air_quality_freshness_seconds": 3600,
    "scoring_eight_hour_coverage": 0.75,
})


def measurement(hour, value=30, *, minutes=60, offset=0, unit="ug/m3", kind="hourly", quality="valid"):
    start = HORIZON.start + hour * HOUR + timedelta(minutes=offset)
    return Observation(value, unit, start, start + timedelta(minutes=minutes), kind, quality)


def average(pollutant, rows, previous=None):
    return aggregate_pollutant(
        pollutant, {SENSOR: rows}, {SENSOR: previous} if previous else {}, HORIZON, NOW, CONFIG,
    )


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
    relaxed = CONFIG.model_copy(update={"air_quality_freshness_seconds": 48 * 3600})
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
    result = aggregate_pollutant("pm25", {SENSOR: rows}, {}, analytical_horizon(as_of), as_of, CONFIG)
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
    result = aggregate_pollutant("o3", {SENSOR: rows}, {}, analytical_horizon(as_of), as_of, CONFIG)
    assert result.average.status == EvidenceStatus.AVAILABLE
    assert result.average.window.end == HORIZON.start + 16 * HOUR
    assert result.average.concentration == 120


def test_one_sensor_per_pollutant_and_current_data_take_precedence():
    other = UUID(int=2)
    combined = {SENSOR: [measurement(i) for i in range(2, 22)]}
    combined[other] = [measurement(i, 40) for i in range(8, 24)]
    selected = aggregate_pollutant("pm25", combined, {}, HORIZON, NOW, CONFIG).average
    assert (selected.sensor_id, selected.status, selected.concentration) == (other, EvidenceStatus.AVAILABLE, 40)
    sparse = {SENSOR: [measurement(i) for i in range(14, 24)], other: [measurement(i) for i in range(5, 15)]}
    assert aggregate_pollutant(
        "pm25", sparse, {}, HORIZON, NOW, CONFIG,
    ).average.status != EvidenceStatus.AVAILABLE
    combined[other] = [measurement(23, 40)]
    selected = aggregate_pollutant("pm25", combined, {}, HORIZON, NOW, CONFIG).average
    assert (selected.sensor_id, selected.status) == (other, EvidenceStatus.INSUFFICIENT_COVERAGE)


@pytest.mark.parametrize("pollutant,window_hours", [("pm25", 24), ("co", 8), ("o3", 8)])
def test_missing_evidence_retains_the_expected_window(pollutant, window_hours):
    result = aggregate_pollutant(pollutant, {}, {}, HORIZON, NOW, CONFIG)
    assert result.average.status == EvidenceStatus.MISSING
    assert result.average.window.end == NOW
    assert result.average.window.end - result.average.window.start == window_hours * HOUR
    assert result.average.coverage == result.average.horizon_coverage == 0
    assert result.average.concentration is None and result.intervals == ()


def test_window_includes_the_exact_end_and_clips_the_first_overlapping_period():
    rows = [
        measurement(-1),
        measurement(-1, offset=30, kind="raw"),
        measurement(23),
        measurement(23, offset=30, kind="raw"),
    ]
    result = average("pm25", rows)
    assert result.intervals == ((HORIZON.start, HORIZON.start + HOUR / 2), (NOW - HOUR, NOW))
    assert result.average.covered_seconds == 5400
    assert result.average.latest_observation_at == NOW
    assert result.average.rejected_observation_count == 2
    assert result.average.status == EvidenceStatus.INSUFFICIENT_COVERAGE


def test_observation_turns_stale_after_the_freshness_limit():
    rows = [measurement(hour) for hour in range(7, 23)]
    fresh = average("pm25", rows).average
    after_limit = NOW + timedelta(microseconds=1)
    stale = aggregate_pollutant(
        "pm25", {SENSOR: rows}, {}, analytical_horizon(after_limit), after_limit, CONFIG,
    ).average
    assert fresh.latest_observation_at == NOW - HOUR
    assert fresh.status == EvidenceStatus.AVAILABLE
    assert stale.covered_seconds == fresh.covered_seconds == 16 * 3600
    assert stale.status == EvidenceStatus.STALE


def test_rolling_coverage_gate_applies_even_when_the_daily_gate_passes():
    rows = [measurement(hour, 2, unit="mg/m3") for hour in range(24) if hour % 3 != 1]
    at_limit = average("co", rows).average
    stricter = CONFIG.model_copy(update={"scoring_eight_hour_coverage": 0.751})
    under_limit = aggregate_pollutant("co", {SENSOR: rows}, {}, HORIZON, NOW, stricter).average
    assert at_limit.status == EvidenceStatus.AVAILABLE
    assert at_limit.coverage == 0.75 and at_limit.concentration == 2
    assert under_limit.horizon_coverage == pytest.approx(16 / 24)
    assert under_limit.status == EvidenceStatus.INSUFFICIENT_COVERAGE
    assert under_limit.concentration is None
