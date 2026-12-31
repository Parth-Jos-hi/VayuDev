from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

import app.api.agent as agent_api
from app.core.security.auth import get_current_user
from app.db.session import get_db
from app.main import app
from app.schemas.agent import AgentResponse


def test_agent_endpoint_requires_authentication():
    with TestClient(app) as client:
        response = client.post("/api/v1/agent/chat", json={"message": "Find venues"})
    assert response.status_code == 401


def test_authenticated_agent_delegates_to_existing_service(monkeypatch):
    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: {"sub": str(uuid4())},
    )
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: None)
    expected = AgentResponse(
        answer="No live evidence is available.",
        limitations=["Insufficient air-quality evidence."],
        executed_at=datetime.now(timezone.utc),
    )
    monkeypatch.setattr(agent_api, "run_agent", lambda db, request: expected)

    with TestClient(app) as client:
        response = client.post("/api/v1/agent/chat", json={"message": "Compare routes"})

    assert response.status_code == 200
    assert response.json()["answer"] == expected.answer
