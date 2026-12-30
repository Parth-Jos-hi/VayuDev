import pytest

import app.services.agent_service as agent_service
from app.core.config import settings
from app.schemas.agent import AgentRequest


def test_agent_returns_clear_response_when_llm_key_is_missing(monkeypatch):
    monkeypatch.setattr(settings, "llm_api_key", None)
    monkeypatch.setattr(agent_service, "build_tool_registry", lambda db: {})

    def unexpected_client():
        pytest.fail("The LLM client should not be created without an API key")

    monkeypatch.setattr(
        agent_service,
        "OpenAICompatibleLLMClient",
        unexpected_client,
    )

    response = agent_service.run_agent(
        None,
        AgentRequest(message="Find a nearby venue"),
    )

    assert "LLM_API_KEY is not configured" in response.answer
    assert response.tools_used == []
    assert response.evidence == []
    assert any("Configure an OpenAI-compatible provider" in item for item in response.limitations)
