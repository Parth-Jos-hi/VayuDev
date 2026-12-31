from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.security.auth import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.schemas.venues import VenueCatalogResponse, VenueDetail


@pytest.fixture
def catalog_client(monkeypatch):
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_current_user] = lambda: {"sub": str(uuid4())}
    app.dependency_overrides[get_db] = lambda: object()
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_catalog_is_public_read(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: object())
    monkeypatch.setattr(
        "app.api.venues.catalog_venues",
        lambda reads, filters: VenueCatalogResponse(
            items=[], limit=filters.limit, offset=filters.offset, total=0, has_more=False,
        ),
    )
    with TestClient(app) as client:
        response = client.get("/api/v1/venues")
    assert response.status_code == 200


@pytest.mark.parametrize(
    "params,field",
    [
        ({"category": "unknown"}, "category"),
        ({"access_type": "public"}, "access_type"),
        ({"verification_status": "approved"}, "verification_status"),
        ({"limit": 0}, "limit"),
        ({"limit": settings.geospatial_max_page_size + 1}, "limit"),
        ({"offset": -1}, "offset"),
        ({"q": "x" * 201}, "q"),
    ],
)
def test_catalog_rejects_invalid_filters(catalog_client, params, field):
    response = catalog_client.get("/api/v1/venues", params=params)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == field


def test_catalog_returns_pagination_envelope(catalog_client, monkeypatch):
    def fake_catalog(venue_reads, filters):
        assert filters.q == "Library"
        assert filters.category == "library"
        assert filters.limit == 1
        assert filters.offset == 2
        return VenueCatalogResponse(items=[], limit=1, offset=2, total=2, has_more=False)

    monkeypatch.setattr("app.api.venues.catalog_venues", fake_catalog)
    response = catalog_client.get(
        "/api/v1/venues",
        params={"q": " Library ", "category": "library", "limit": 1, "offset": 2},
    )

    assert response.status_code == 200
    assert response.json() == {
        "items": [], "limit": 1, "offset": 2, "total": 2, "has_more": False,
    }


def test_venue_detail_returns_public_fields_only(catalog_client, monkeypatch):
    venue_id = uuid4()
    detail = VenueDetail(
        id=venue_id,
        name="Example Library",
        category="library",
        address=None,
        latitude=28.6,
        longitude=77.2,
        access_type="unknown",
        verification_status="pending",
        public_access_verified="unknown",
        opening_hours=None,
        fee=None,
        website=None,
        wheelchair=None,
        indoor_space_verified="unknown",
        air_conditioning_verified="unknown",
        emergency_access_verified="unknown",
        source="osm",
        last_synced_at=None,
        last_verified=None,
    )
    monkeypatch.setattr("app.api.venues.venue_detail", lambda reads, key: detail)

    response = catalog_client.get(f"/api/v1/venues/{venue_id}")

    assert response.status_code == 200
    assert response.json()["id"] == str(venue_id)
    assert "verification_notes" not in response.json()
    assert "verification_source" not in response.json()
    assert "operator" not in response.json()
    assert "phone" not in response.json()
    assert "email" not in response.json()


def test_venue_detail_returns_404_for_missing_venue(catalog_client, monkeypatch):
    def missing(venue_reads, venue_id):
        raise LookupError("Venue not found")

    monkeypatch.setattr("app.api.venues.venue_detail", missing)
    response = catalog_client.get(f"/api/v1/venues/{uuid4()}")
    assert response.status_code == 404


def test_venue_detail_rejects_invalid_uuid(catalog_client):
    response = catalog_client.get("/api/v1/venues/not-a-uuid")
    assert response.status_code == 422


def test_nearby_route_remains_registered():
    paths = app.openapi()["paths"]
    assert "/api/v1/venues/nearby" in paths
    assert "/api/v1/venues" in paths
    assert "/api/v1/venues/{venue_id}" in paths
    assert not paths["/api/v1/venues"]["get"].get("security")
    assert not paths["/api/v1/venues/{venue_id}"]["get"].get("security")
    assert paths["/api/v1/venues/nearby"]["get"]["security"]
