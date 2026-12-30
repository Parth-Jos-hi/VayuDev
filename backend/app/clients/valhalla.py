from typing import Any

from app.clients.base import BaseHTTPClient
from app.core.config import settings
from app.core.exceptions import InvalidProviderResponse


class ValhallaClient(BaseHTTPClient):
    def __init__(self) -> None:
        super().__init__(
            base_url=settings.valhalla_base_url,
            timeout_seconds=settings.valhalla_http_timeout_seconds,
            max_retries=settings.valhalla_max_retries,
            backoff_seconds=settings.valhalla_retry_backoff_seconds,
            max_request_budget=settings.valhalla_max_request_budget,
        )

    def route(
        self,
        origin_latitude: float,
        origin_longitude: float,
        destination_latitude: float,
        destination_longitude: float,
        alternatives: int,
    ) -> dict[str, Any]:
        payload = {
            "locations": [
                {"lat": origin_latitude, "lon": origin_longitude},
                {"lat": destination_latitude, "lon": destination_longitude},
            ],
            "costing": "pedestrian",
            "units": "kilometers",
            "alternates": alternatives,
        }
        response = self.post("/route", json=payload)
        if not isinstance(response, dict):
            raise InvalidProviderResponse("Valhalla response must be a JSON object")
        return response
