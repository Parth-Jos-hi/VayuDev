import pytest

from app.clients.valhalla import ValhallaClient
from app.core.exceptions import InvalidProviderResponse


def test_route_rejects_non_object_provider_payload(monkeypatch):
    monkeypatch.setattr(ValhallaClient, "post", lambda *args, **kwargs: [])
    client = ValhallaClient()

    try:
        with pytest.raises(
            InvalidProviderResponse,
            match="Valhalla response must be a JSON object",
        ):
            client.route(28.6, 77.2, 28.61, 77.21, 0)
    finally:
        client.close()
