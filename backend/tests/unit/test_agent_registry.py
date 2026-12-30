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
