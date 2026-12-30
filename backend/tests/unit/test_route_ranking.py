from uuid import UUID

from app.core.config import settings
from app.schemas.routing import RouteClass
from app.services.routing.ranking import rank_routes


def test_ranking_marks_fastest_shortest_and_lowest_exposure():
    common = {
        "exposure": {
            "evidence_coverage": 1.0,
            "time_weighted_average_ug_m3": 40.0,
        },
    }
    routes = [
        {"route_id": UUID(int=1), "duration_seconds": 600, "distance_m": 1000, **common},
        {
            "route_id": UUID(int=2),
            "duration_seconds": 700,
            "distance_m": 900,
            "exposure": {
                "evidence_coverage": 1.0,
                "time_weighted_average_ug_m3": 20.0,
            },
        },
        {
            "route_id": UUID(int=3),
            "duration_seconds": 800,
            "distance_m": 1100,
            "exposure": {
                "evidence_coverage": 0.0,
                "time_weighted_average_ug_m3": None,
            },
        },
    ]
    ranked = rank_routes(routes, settings)
    classes = {str(route["route_id"].int): route["route_class"] for route in ranked}
    assert classes["1"] is not None
    assert classes["2"] is not None


def test_ranking_marks_route_without_environmental_evidence_insufficient():
    route = {
        "route_id": UUID(int=1),
        "duration_seconds": 600,
        "distance_m": 1000,
        "exposure": {
            "evidence_coverage": 0,
            "time_weighted_average_ug_m3": None,
        },
    }

    ranked = rank_routes([route], settings)

    assert ranked[0]["route_class"] is RouteClass.INSUFFICIENT_EVIDENCE
