from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security.auth import get_current_user
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.db.session import get_db
from app.main import app
from app.schemas.scoring import RecommendationResponse, StationAQIResponse, VenueScoreResponse


STATION_ID = UUID(int=20)
SENSOR_ID = UUID(int=21)
VENUE_ID = UUID(int=2)
STATION = f"/api/v1/air-quality/stations/{STATION_ID}/aqi"
VENUE = f"/api/v1/venues/{VENUE_ID}/score"
RECOMMENDATIONS = "/api/v1/recommendations"
ORIGIN = {"latitude": 28.6, "longitude": 77.2}
AS_OF = datetime(2026, 11, 25, 10, 10, tzinfo=timezone.utc)
AT = {"as_of": AS_OF.isoformat()}


@pytest.fixture
def authenticated_client(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: {"sub": str(uuid4())})
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())
    with TestClient(app) as client:
        yield client


@pytest.fixture
def scoring_reads(monkeypatch):
    monkeypatch.setattr(settings, "air_quality_freshness_seconds", 3600)
    far, near = (
        SimpleNamespace(
            id=UUID(int=number), name=f"Library {number}", category="library",
            latitude=28.6, longitude=77.2, distance_m=distance, access_type="explicitly_permitted",
            verification_status="verified", public_access_verified="yes", wheelchair="limited",
        )
        for number, distance in [(1, 800), (2, 100)]
    )
    monkeypatch.setattr(AirQualityReads, "station", Mock(return_value=SimpleNamespace(id=STATION_ID, source="openaq")))
    monkeypatch.setattr(VenueReads, "scoring_venue", Mock(return_value=near))
    monkeypatch.setattr(VenueReads, "recommendation_candidates", Mock(return_value=[far, near]))
    monkeypatch.setattr(AirQualityReads, "scoring_station_matches", lambda self, ids, radius: [
        (venue_id, STATION_ID, "openaq", 100.0) for venue_id in ids
    ])
    monkeypatch.setattr(AirQualityReads, "colocated_station_pairs", Mock(return_value=[]))
    monkeypatch.setattr(AirQualityReads, "last_scoring_observations_before", Mock(return_value=[]))
    monkeypatch.setattr(AirQualityReads, "scoring_history", Mock(return_value=[
        SimpleNamespace(
            station_id=STATION_ID, sensor_id=SENSOR_ID, pollutant="pm25",
            period_start=AS_OF - timedelta(hours=hour + 1), period_end=AS_OF - timedelta(hours=hour),
            value=30, unit="µg/m³", aggregation_type="hourly", quality_status="valid",
        )
        for hour in range(24)
    ]))


@pytest.mark.parametrize("path", [STATION, VENUE, RECOMMENDATIONS])
def test_scoring_requires_bearer_token(path):
    with TestClient(app) as client:
        response = client.get(path)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("path", [STATION, VENUE, RECOMMENDATIONS])
@pytest.mark.parametrize("authorization", ["Basic dGVzdA==", "Bearer not-a-jwt"])
def test_scoring_rejects_wrong_authentication_scheme_or_malformed_token(path, authorization):
    with TestClient(app) as client:
        response = client.get(path, params=ORIGIN | AT, headers={"Authorization": authorization})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert isinstance(response.json()["detail"], str)


@pytest.mark.parametrize("path,query,field", [
    (STATION, {"as_of": "2026-11-30T15:00:00"}, "as_of"),
    (STATION, {"as_of": "9999-01-01T00:00:00Z"}, "as_of"),
    (VENUE, {"longitude": 77.2}, "latitude"),
    (VENUE, ORIGIN | {"latitude": "NaN"}, "latitude"),
    (VENUE, ORIGIN | {"station_radius_m": 0}, "station_radius_m"),
    ("/api/v1/air-quality/stations/bad-id/aqi", {}, "station_id"),
    ("/api/v1/venues/bad-id/score", ORIGIN, "venue_id"),
    (RECOMMENDATIONS, ORIGIN | {"limit": 0}, "limit"),
    (RECOMMENDATIONS, ORIGIN | {"longitude": 181}, "longitude"),
    (RECOMMENDATIONS, ORIGIN | {"radius_m": 1000000}, "radius_m"),
    (RECOMMENDATIONS, ORIGIN | {"category": "office"}, "category"),
])
def test_scoring_validates_inputs(path, query, field, authenticated_client):
    response = authenticated_client.get(path, params=query)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == field


def test_scoring_has_authenticated_swagger_contracts():
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 200
        paths = client.get("/openapi.json").json()["paths"]
    for path in (
        "/api/v1/air-quality/stations/{station_id}/aqi",
        "/api/v1/venues/{venue_id}/score", RECOMMENDATIONS,
        "/api/v1/air-quality/stations/nearby", "/api/v1/venues/nearby", "/api/v1/venues/{venue_id}/air-quality",
    ):
        assert paths[path]["get"]["security"] == [{"HTTPBearer": []}]


def test_known_station_serializes_available_pm25_and_insufficient_overall_aqi(authenticated_client, scoring_reads):
    response = authenticated_client.get(STATION, params=AT)
    assert response.status_code == 200
    result = StationAQIResponse.model_validate_json(response.content)
    pm25 = next(item for item in result.averages if item.pollutant == "pm25")
    assert (result.station_id, result.as_of) == (STATION_ID, AS_OF)
    assert (pm25.status, pm25.concentration, pm25.covered_seconds) == ("available", 30, 86400)
    assert result.aqi.status == "insufficient_data" and result.aqi.index is None


def test_venue_score_serialization_agrees_with_first_ranked_result(authenticated_client, scoring_reads):
    single = authenticated_client.get(VENUE, params=ORIGIN | AT)
    ranked = authenticated_client.get(RECOMMENDATIONS, params=ORIGIN | AT | {"limit": 1})
    assert single.status_code == ranked.status_code == 200
    score = VenueScoreResponse.model_validate_json(single.content)
    recommendations = RecommendationResponse.model_validate_json(ranked.content)
    best, = recommendations.recommendations
    assert (best.venue_id, best.rank, recommendations.eligible_count) == (VENUE_ID, 1, 2)
    assert score.score is not None and best.score == score.score
    assert best.components == score.components
    assert best.components.environment.factor == pytest.approx(0.90)
    assert best.environment.confidence.level == "low"
    assert best.environment == score.environment


def test_stale_station_evidence_produces_an_unscored_candidate(authenticated_client, scoring_reads, monkeypatch):
    monkeypatch.setattr(AirQualityReads, "scoring_history", Mock(return_value=[]))
    monkeypatch.setattr(AirQualityReads, "last_scoring_observations_before", Mock(return_value=[
        SimpleNamespace(station_id=STATION_ID, pollutant="pm25", sensor_id=SENSOR_ID,
                        period_end=AS_OF - timedelta(hours=28)),
    ]))
    response = authenticated_client.get(RECOMMENDATIONS, params=ORIGIN | AT | {"limit": 1})
    assert response.status_code == 200
    result = RecommendationResponse.model_validate_json(response.content)
    candidate, = result.unscored_candidates
    assert (result.status, result.unscored_count) == ("insufficient_evidence", 2)
    assert result.recommendations == []
    assert candidate.score is None and candidate.environment.confidence.score is None
    assert candidate.environment.estimates[0].status == "stale"


def test_empty_search_serializes_empty_groups(authenticated_client, monkeypatch):
    monkeypatch.setattr(VenueReads, "recommendation_candidates", Mock(return_value=[]))
    response = authenticated_client.get(RECOMMENDATIONS, params=ORIGIN | AT)
    assert response.status_code == 200
    result = RecommendationResponse.model_validate_json(response.content)
    assert result.status == "no_eligible_venues" and result.eligible_count == 0
    assert result.recommendations == result.provisional_candidates == result.unscored_candidates == []


def test_well_formed_unknown_station_and_venue_ids_return_404(authenticated_client, monkeypatch):
    monkeypatch.setattr(AirQualityReads, "station", Mock(return_value=None))
    monkeypatch.setattr(VenueReads, "scoring_venue", Mock(return_value=None))
    station = authenticated_client.get(STATION, params=AT)
    venue = authenticated_client.get(VENUE, params=ORIGIN | AT)
    assert station.status_code == venue.status_code == 404
    assert station.json() == {"detail": "Air quality station not found"}
    assert venue.json() == {"detail": "Venue not found"}
