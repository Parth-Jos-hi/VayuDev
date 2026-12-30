from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import app.api.routing as routing_api
from app.core.exceptions import ExternalServiceError, InvalidProviderResponse
from app.core.security.auth import get_current_user
from app.db.session import get_db
from app.main import app


@pytest.fixture
def authenticated_client(monkeypatch):
    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: {"sub": str(uuid4())},
    )
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: None)
    with TestClient(app) as client:
        yield client


def route_request() -> dict:
    return {
        "origin": {"latitude": 28.6, "longitude": 77.2},
        "destination": {"latitude": 28.61, "longitude": 77.21},
    }


def test_compare_rejects_out_of_range_coordinates(authenticated_client):
    request = route_request()
    request["origin"]["latitude"] = 91

    response = authenticated_client.post(
        "/api/v1/routing/compare",
        json=request,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "provider_error",
    [
        ExternalServiceError("External API request timed out"),
        ExternalServiceError("External API returned HTTP status 503"),
        InvalidProviderResponse("External API returned a non-JSON response"),
    ],
)
def test_compare_returns_bad_gateway_for_provider_errors(
    authenticated_client,
    monkeypatch,
    provider_error,
):
    def fail(*args):
        raise provider_error

    monkeypatch.setattr(routing_api, "compare_routes", fail)

    response = authenticated_client.post(
        "/api/v1/routing/compare",
        json=route_request(),
    )

    assert response.status_code == 502
    assert response.json()["detail"] == str(provider_error)
