from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.security.auth import get_current_user
from app.main import app


STATION = f"/api/v1/air-quality/stations/{uuid4()}/aqi"
VENUE = f"/api/v1/venues/{uuid4()}/score"
RECOMMENDATIONS = "/api/v1/recommendations"
ORIGIN = {"latitude": 28.6, "longitude": 77.2}


@pytest.mark.parametrize("path", [STATION, VENUE, RECOMMENDATIONS])
def test_scoring_requires_bearer_token(path):
    with TestClient(app) as client:
        response = client.get(path)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("path,query,field", [
    (STATION, {"as_of": "2026-11-30T15:00:00"}, "as_of"),
    (STATION, {"as_of": "9999-01-01T00:00:00Z"}, "as_of"),
    (VENUE, {"longitude": 77.2}, "latitude"),
    (VENUE, ORIGIN | {"station_radius_m": 0}, "station_radius_m"),
    (RECOMMENDATIONS, ORIGIN | {"limit": 0}, "limit"),
    (RECOMMENDATIONS, ORIGIN | {"radius_m": 1000000}, "radius_m"),
    (RECOMMENDATIONS, ORIGIN | {"category": "office"}, "category"),
])
def test_scoring_validates_inputs(path, query, field, monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: {"sub": str(uuid4())})
    with TestClient(app) as client:
        response = client.get(path, params=query)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == field


def test_scoring_has_authenticated_swagger_contracts():
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 200
        paths = client.get("/openapi.json").json()["paths"]
    for path in (
        "/api/v1/air-quality/stations/{station_id}/aqi",
        "/api/v1/venues/{venue_id}/score", RECOMMENDATIONS,
    ):
        assert paths[path]["get"]["security"] == [{"HTTPBearer": []}]
