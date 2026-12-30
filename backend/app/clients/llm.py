from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ExternalServiceError, InvalidProviderResponse


class OpenAICompatibleLLMClient:
    def __init__(self) -> None:
        api_key = settings.llm_api_key.get_secret_value() if settings.llm_api_key else None
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        self._client = httpx.Client(
            base_url=settings.llm_base_url,
            headers=headers,
            timeout=settings.llm_http_timeout_seconds,
        )

    def close(self) -> None:
        self._client.close()

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if settings.llm_api_key is None:
            raise AuthenticationError("LLM_API_KEY is not configured")
        payload = {
            "model": settings.llm_model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
        }
        last_error: ExternalServiceError | None = None
        for attempt in range(settings.llm_max_retries + 1):
            try:
                response = self._client.post("/chat/completions", json=payload)
            except httpx.TimeoutException:
                last_error = ExternalServiceError("LLM request timed out")
            except httpx.RequestError:
                last_error = ExternalServiceError("LLM request failed due to a network error")
            else:
                if response.status_code in (401, 403):
                    raise AuthenticationError("LLM authentication failed")
                if response.is_error:
                    raise ExternalServiceError(
                        f"LLM provider returned HTTP status {response.status_code}"
                    )
                try:
                    data = response.json()
                except ValueError:
                    raise InvalidProviderResponse("LLM provider returned invalid JSON")
                if not isinstance(data, dict):
                    raise InvalidProviderResponse("LLM provider response must be an object")
                return data
            if attempt >= settings.llm_max_retries:
                break
        if last_error:
            raise last_error
        raise ExternalServiceError("LLM request failed")
