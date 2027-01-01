from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.core.config import settings
from app.schemas.scoring import ConfidenceLevel, EvidenceStatus
from app.services.routing import exposure
from app.services.routing.geometry import line_distance_m


class _Repository:
    def __init__(self, stations):
        self.stations = stations

    def stations_in_bounds(self, south, north, west, east):
        return self.stations


def _estimate(concentration, status=EvidenceStatus.AVAILABLE):
    return SimpleNamespace(
        pollutant="pm25", concentration=concentration, status=status,
    )


def test_route_exposure_time_weights_segments_and_reports_coverage(monkeypatch):
    concentrations = iter((20.0, 40.0))
    monkeypatch.setattr(
        exposure, "_sample_estimate",
        lambda *args: ([_estimate(next(concentrations))], 2),
    )
    monkeypatch.setattr(
        exposure, "environmental_confidence",
        lambda *args: SimpleNamespace(score=0.9),
    )
    monkeypatch.setattr(exposure, "scoring_station_averages", lambda *args: {})

    geometry = [[77.0, 28.0], [77.01, 28.0], [77.02, 28.0]]
    distance = 1.2 * line_distance_m(geometry)  # Original route bends between sampled points.
    result = exposure.calculate_route_exposure(
        _Repository([SimpleNamespace(id="station-1")]), geometry, distance,
        100.0, datetime(2026, 1, 1, tzinfo=timezone.utc), settings,
    )

    assert result["evidence_coverage"] == 1.0
    assert result["covered_duration_seconds"] == 100.0
    assert result["missing_duration_seconds"] == 0.0
    assert result["time_weighted_average_ug_m3"] == pytest.approx(30.0)
    assert result["proxy_ug_m3_seconds"] == pytest.approx(3000.0)
    assert result["confidence"] is ConfidenceLevel.HIGH
    assert [segment["pm25_concentration_ug_m3"] for segment in result["segments"]] == [20.0, 40.0]
    assert all("_confidence_score" not in segment for segment in result["segments"])


def test_route_exposure_without_stations_has_no_proxy_and_insufficient_confidence(monkeypatch):
    monkeypatch.setattr(
        exposure, "_sample_estimate",
        lambda *args: ([_estimate(None, EvidenceStatus.MISSING)], 0),
    )
    monkeypatch.setattr(
        exposure, "environmental_confidence",
        lambda *args: SimpleNamespace(score=None),
    )
    monkeypatch.setattr(exposure, "scoring_station_averages", lambda *args: {})

    geometry = [[77.0, 28.0], [77.01, 28.0]]
    result = exposure.calculate_route_exposure(
        _Repository([]), geometry, line_distance_m(geometry), 50.0,
        datetime(2026, 1, 1, tzinfo=timezone.utc), settings,
    )

    assert result["proxy_ug_m3_seconds"] is None
    assert result["time_weighted_average_ug_m3"] is None
    assert result["evidence_coverage"] == 0.0
    assert result["covered_duration_seconds"] == 0.0
    assert result["missing_duration_seconds"] == 50.0
    assert result["confidence"] is ConfidenceLevel.INSUFFICIENT
    assert "No fixed monitoring stations were found near the route." in result["limitations"]


def test_route_exposure_rejects_invalid_geometry_or_distance():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    repository = _Repository([])

    for geometry, distance in (([[77.0, 28.0]], 10.0), ([[77.0, 28.0], [77.1, 28.0]], 0.0)):
        with pytest.raises(ValueError, match="Route geometry and distance must be valid"):
            exposure.calculate_route_exposure(repository, geometry, distance, 10.0, now, settings)
