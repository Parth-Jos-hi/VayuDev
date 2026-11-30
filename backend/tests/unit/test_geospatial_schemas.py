from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.schemas.geospatial import NearbyStationQuery, NearbyVenueQuery, VenueAirQualityQuery
from app.services.air_quality_reads import observation_age


@pytest.mark.parametrize("field,value", [
    ("latitude", -90.01),
    ("latitude", True),
    ("latitude", float("nan")),
    ("longitude", 180.01),
    ("longitude", float("inf")),
    ("radius_m", 0),
    ("radius_m", 1.1),
    ("radius_m", settings.geospatial_max_venue_radius_m + 1),
    ("station_radius_m", settings.geospatial_max_station_radius_m + 1),
    ("station_limit", settings.geospatial_max_stations_per_venue + 1),
    ("limit", settings.geospatial_max_page_size + 1),
    ("offset", -1),
    ("offset", settings.geospatial_max_offset + 1),
    ("category", "office"),
    ("access_type", "public"),
    ("verification_status", "unverified"),
    ("pollutant", "pm1"),
])
def test_invalid_venue_query(field, value):
    with pytest.raises(ValidationError) as error:
        NearbyVenueQuery(**({"latitude": 28.6, "longitude": 77.2} | {field: value}))
    assert error.value.errors()[0]["loc"] == (field,)


def test_configured_defaults_and_coordinate_bounds():
    venue = NearbyVenueQuery(latitude=-90, longitude=180)
    station = NearbyStationQuery(latitude=90, longitude=-180)
    context = VenueAirQualityQuery()
    assert (venue.radius_m, venue.limit) == (settings.geospatial_venue_radius_m, settings.geospatial_page_size)
    assert station.radius_m == context.station_radius_m == settings.geospatial_station_radius_m
    assert context.station_limit == settings.geospatial_stations_per_venue


@pytest.mark.parametrize("field", [
    "geospatial_venue_radius_m", "geospatial_station_radius_m",
    "geospatial_page_size", "geospatial_stations_per_venue",
])
def test_geospatial_default_cannot_exceed_configured_maximum(field):
    with pytest.raises(ValidationError, match=field.upper()):
        Settings(**{field: 10**9})


def test_freshness_includes_cutoff_without_rounding_away_staleness():
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    threshold = settings.air_quality_freshness_seconds
    cutoff = now - timedelta(seconds=threshold)
    assert observation_age(cutoff, now) == (threshold, True)
    assert observation_age(cutoff - timedelta(microseconds=1), now) == (threshold, False)
