from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security.auth import get_current_user
from app.main import app


VENUES = "/api/v1/venues"
STATIONS = "/api/v1/air-quality/stations"


@pytest.mark.parametrize("path", [
    f"{VENUES}/nearby", f"{VENUES}/{uuid4()}/air-quality", f"{STATIONS}/nearby",
])
def test_geospatial_requires_bearer_token(path):
    with TestClient(app) as client:
        response = client.get(path, params={"latitude": 28.6, "longitude": 77.2})
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("path,query,field", [
    (f"{VENUES}/nearby", {"latitude": "NaN", "longitude": 77.2}, "latitude"),
    (f"{VENUES}/nearby", {"latitude": 28.6}, "longitude"),
    (f"{VENUES}/nearby", {"latitude": 28.6, "longitude": 181}, "longitude"),
    (f"{VENUES}/nearby", {"latitude": 28.6, "longitude": 77.2, "limit": 0}, "limit"),
    (f"{VENUES}/nearby", {"latitude": 28.6, "longitude": 77.2, "category": "unknown"}, "category"),
    (f"{STATIONS}/nearby", {"latitude": 28.6, "longitude": 77.2, "pollutant": "pm1"}, "pollutant"),
    (
        f"{STATIONS}/nearby",
        {"latitude": 28.6, "longitude": 77.2, "radius_m": settings.geospatial_max_station_radius_m + 1},
        "radius_m",
    ),
    (f"{VENUES}/{uuid4()}/air-quality", {"station_radius_m": 0}, "station_radius_m"),
    (f"{VENUES}/invalid/air-quality", {}, "venue_id"),
])
def test_geospatial_request_validation(path, query, field, monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: {"sub": str(uuid4())})
    with TestClient(app) as client:
        response = client.get(path, params=query)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == field


def test_geospatial_endpoints_have_openapi_contracts():
    paths = app.openapi()["paths"]
    venue = paths[f"{VENUES}/nearby"]["get"]
    assert venue["security"] == [{"HTTPBearer": []}]
    assert {parameter["name"] for parameter in venue["parameters"]} >= {
        "latitude", "longitude", "radius_m", "limit", "offset", "include_air_quality",
    }
    assert f"{VENUES}/{{venue_id}}/air-quality" in paths
    assert f"{STATIONS}/nearby" in paths
