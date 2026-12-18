from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import TypeAdapter, ValidationError

from app.core.config import settings
from app.schemas.air_quality import Pollutant
from app.schemas.scoring import AQICategory, AQIStatus, EvidenceStatus
from app.services.scoring.aggregation import Observation, aggregate_pollutant, analytical_horizon
from app.services.scoring.aqi import overall_aqi, pollutant_sub_index


# CPCB National Air Quality Index technical report, table 3.11.
# The starred upper ozone bands use one-hour values.
@pytest.mark.parametrize("pollutant,concentrations", [
    ("pm25", (0, 30, 31, 60, 61, 90, 91, 120, 121, 250)),
    ("pm10", (0, 50, 51, 100, 101, 250, 251, 350, 351, 430)),
    ("no2", (0, 40, 41, 80, 81, 180, 181, 280, 281, 400)),
    ("so2", (0, 40, 41, 80, 81, 380, 381, 800, 801, 1600)),
    ("co", (0, 1, 1.1, 2, 2.1, 10, 10.1, 17, 17.1, 34)),
    ("o3", (0, 50, 51, 100, 101, 168, 169, 208)),
    ("nh3", (0, 200, 201, 400, 401, 800, 801, 1200, 1201, 1800)),
    ("pb", (0, 0.5, 0.6, 1, 1.1, 2, 2.1, 3, 3.1, 3.5)),
])
def test_sub_indices_match_published_finite_breakpoints(pollutant, concentrations):
    indices = (0, 50, 51, 100, 101, 200, 201, 300, 301, 400)
    categories = (
        AQICategory.GOOD, AQICategory.GOOD,
        AQICategory.SATISFACTORY, AQICategory.SATISFACTORY,
        AQICategory.MODERATELY_POLLUTED, AQICategory.MODERATELY_POLLUTED,
        AQICategory.POOR, AQICategory.POOR,
        AQICategory.VERY_POOR, AQICategory.VERY_POOR,
    )
    for offset, concentration in enumerate(concentrations):
        result = pollutant_sub_index(pollutant, concentration, EvidenceStatus.AVAILABLE)
        assert result.status == AQIStatus.NUMERIC
        assert result.index == indices[offset], f"{pollutant} at {concentration}"
        assert result.category == categories[offset]


@pytest.mark.parametrize("pollutant,concentration,expected_index", [
    ("pm25", 30.49, 50),
    ("pm25", 30.5, 51),
    ("pm25", 30.51, 51),
    ("pm25", 45, 75),
    ("pm25", 150, 323),
    ("no2", 130.5, 151),
    ("co", 13.55, 251),
])
def test_interpolation_rounds_half_up_once(pollutant, concentration, expected_index):
    result = pollutant_sub_index(pollutant, concentration, EvidenceStatus.AVAILABLE)
    assert result.index == expected_index


@pytest.mark.parametrize("concentration", [-0.01, float("nan"), float("inf"), float("-inf")])
def test_invalid_concentrations_have_no_sub_index(concentration):
    result = pollutant_sub_index("pm25", concentration, EvidenceStatus.AVAILABLE)
    assert (result.status, result.reason) == (AQIStatus.INSUFFICIENT_DATA, "invalid_concentration")
    assert result.index is None and result.category is None


@pytest.mark.parametrize("status", [
    EvidenceStatus.MISSING, EvidenceStatus.STALE, EvidenceStatus.INSUFFICIENT_COVERAGE,
])
def test_unavailable_evidence_has_no_sub_index(status):
    result = pollutant_sub_index("pm25", 45, status)
    assert (result.status, result.reason) == (AQIStatus.INSUFFICIENT_DATA, status.value)
    assert result.index is None and result.category is None


def test_missing_concentration_has_no_sub_index():
    result = pollutant_sub_index("pm25", None, EvidenceStatus.AVAILABLE)
    assert result.status == AQIStatus.INSUFFICIENT_DATA
    assert result.index is None


def test_unsupported_pollutant_is_rejected_by_input_contract():
    with pytest.raises(ValidationError, match="literal_error"):
        TypeAdapter(Pollutant).validate_python("pm1")


@pytest.mark.parametrize("pollutant,above_boundary", [
    ("pm25", 250.001), ("pm10", 430.001), ("no2", 400.001), ("so2", 1600.001),
    ("co", 34.001), ("nh3", 1800.001), ("pb", 3.501),
])
def test_open_ended_severe_band_has_no_numeric_index(pollutant, above_boundary):
    result = pollutant_sub_index(pollutant, above_boundary, EvidenceStatus.AVAILABLE)
    assert (result.status, result.category) == (AQIStatus.CATEGORY_ONLY, AQICategory.SEVERE)
    assert result.index is None and result.lower_bound == 401


def test_upper_eight_hour_ozone_has_an_unresolved_sub_index():
    result = pollutant_sub_index("o3", 208.001, EvidenceStatus.AVAILABLE)
    assert result.status == AQIStatus.UNRESOLVED
    assert result.index is None and result.category is None and result.lower_bound == 300


@pytest.mark.parametrize("readings", [
    [],
    [("pm25", 30), ("pm10", 50)],
    [("pm25", 30), ("pm25", 45), ("no2", 40)],
    [("no2", 40), ("so2", 40), ("co", 1)],
    [("pm10", 431), ("no2", 40)],
])
def test_overall_aqi_requires_three_distinct_pollutants_including_pm(readings):
    result = overall_aqi(
        pollutant_sub_index(pollutant, value, EvidenceStatus.AVAILABLE)
        for pollutant, value in readings
    )
    assert result.status == AQIStatus.INSUFFICIENT_DATA
    assert result.index is None and result.category is None and not result.dominant_pollutants


def test_worst_sub_index_determines_overall_aqi_with_stable_dominant_ties():
    indices = [
        pollutant_sub_index("no2", 80, EvidenceStatus.AVAILABLE),
        pollutant_sub_index("pm10", 100, EvidenceStatus.AVAILABLE),
        pollutant_sub_index("pm25", 45, EvidenceStatus.AVAILABLE),
        pollutant_sub_index("so2", 1600, EvidenceStatus.STALE),
    ]
    result = overall_aqi(indices)
    assert (result.status, result.index, result.category) == (AQIStatus.NUMERIC, 100, AQICategory.SATISFACTORY)
    assert result.dominant_pollutants == ["pm10", "no2"]
    assert overall_aqi(reversed(indices)) == result


def test_overall_aqi_retains_unresolved_ozone_and_supported_severe_states():
    indices = [
        pollutant_sub_index("pm25", 30, EvidenceStatus.AVAILABLE),
        pollutant_sub_index("no2", 40, EvidenceStatus.AVAILABLE),
        pollutant_sub_index("o3", 209, EvidenceStatus.AVAILABLE),
    ]
    unresolved = overall_aqi(indices)
    assert (unresolved.status, unresolved.index, unresolved.category) == (AQIStatus.UNRESOLVED, None, None)

    indices.append(pollutant_sub_index("pm10", 431, EvidenceStatus.AVAILABLE))
    severe = overall_aqi(indices)
    assert (severe.status, severe.index, severe.category) == (AQIStatus.CATEGORY_ONLY, None, AQICategory.SEVERE)
    assert severe.dominant_pollutants == ["pm10"]


@pytest.mark.parametrize("pollutant,value,unit,window_hours", [
    ("pm25", 30, "µg/m³", 24),
    ("co", 1, "mg/m³", 8),
    ("o3", 50, "µg/m³", 8),
])
@pytest.mark.parametrize("hours,expected_index", [(1, None), (16, 50)])
def test_sub_index_uses_the_pollutants_coverage_qualified_window(
    pollutant, value, unit, window_hours, hours, expected_index,
):
    as_of = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
    horizon = analytical_horizon(as_of)
    hour = timedelta(hours=1)
    observations = [
        Observation(value, unit, as_of - (offset + 1) * hour, as_of - offset * hour, "hourly", "valid")
        for offset in range(hours)
    ]
    average = aggregate_pollutant(pollutant, {UUID(int=1): observations}, {}, horizon, as_of, settings).average
    result = pollutant_sub_index(pollutant, average.concentration, average.status)
    assert average.window.end - average.window.start == window_hours * hour
    assert result.index == expected_index
