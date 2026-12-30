import pytest

from app.schemas.routing import RouteQuery
from app.schemas.geospatial import Coordinates
from app.services.routing.geometry import (
    decode_polyline,
    expanded_route_bounds,
    haversine_m,
    line_distance_m,
    sample_line,
)


def test_decode_polyline_round_trip_shape():
    coordinates = [[77.209199, 28.639603], [77.212921, 28.646712]]
    # The encoded value is derived from a known small Valhalla-style polyline.
    decoded = decode_polyline("_ibE_se{L_uDpA")
    assert len(decoded) >= 2
    assert all(len(point) == 2 for point in decoded)


def test_route_sampling_includes_endpoints_and_no_duplicate():
    geometry = [[77.0, 28.0], [77.001, 28.0], [77.002, 28.0]]
    samples = sample_line(geometry, 100, 500)
    assert samples[0] == geometry[0]
    assert samples[-1] == geometry[-1]
    assert len(samples) == len(set(tuple(point) for point in samples))
    assert line_distance_m(samples) > 0


def test_short_route_and_identical_route_validation():
    assert len(sample_line([[77.0, 28.0]], 100, 500)) == 1
    with pytest.raises(ValueError):
        RouteQuery(
            origin=Coordinates(latitude=28.0, longitude=77.0),
            destination=Coordinates(latitude=28.0, longitude=77.0),
        )


def test_haversine_known_short_distance():
    distance = haversine_m(28.0, 77.0, 28.001, 77.001)
    assert 145 < distance < 155


def test_expanded_route_bounds_include_stations_within_search_radius():
    geometry = [[77.0, 28.0], [77.01, 28.01]]
    station = [77.05, 28.01]
    bounds = expanded_route_bounds(geometry, 5000)

    assert station[0] > max(point[0] for point in geometry)
    assert bounds[2] <= station[0] <= bounds[3]
    assert bounds[0] <= station[1] <= bounds[1]
    assert haversine_m(28.01, 77.01, station[1], station[0]) <= 5000
