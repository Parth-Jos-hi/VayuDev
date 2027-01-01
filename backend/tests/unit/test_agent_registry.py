from app.agents.tool_registry import build_tool_registry, openai_tool_definitions


def test_agent_registry_contains_expected_tools():
    registry = build_tool_registry(None)
    assert set(registry) == {
        "discover_venues",
        "get_station_aqi",
        "get_venue_score",
        "recommend_venues",
        "compare_routes",
    }
    definitions = openai_tool_definitions(registry)
    assert {item["function"]["name"] for item in definitions} == set(registry)


def test_station_aqi_tool_forwards_historical_time(monkeypatch):
    from datetime import datetime, timezone
    from uuid import uuid4
    from unittest.mock import Mock

    from app.agents import tool_registry

    station = object()
    service = Mock(return_value=object())
    monkeypatch.setattr(tool_registry, "require_station", lambda repo, station_id: station)
    monkeypatch.setattr(tool_registry, "station_aqi", service)
    tool = build_tool_registry(None)["get_station_aqi"]
    instant = datetime(2026, 11, 14, tzinfo=timezone.utc)
    result = tool.executor(tool.argument_model(station_id=uuid4(), as_of=instant))
    assert result is service.return_value
    assert service.call_args.args[1:] == (station, instant)
