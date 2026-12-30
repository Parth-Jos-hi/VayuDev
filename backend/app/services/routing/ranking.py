from math import fsum

from app.core.config import Settings
from app.schemas.routing import RouteClass


def rank_routes(routes: list[dict], config: Settings) -> list[dict]:
    if not routes:
        return routes
    fastest = min(routes, key=lambda route: (route["duration_seconds"], route["distance_m"], route["route_id"]))
    shortest = min(routes, key=lambda route: (route["distance_m"], route["duration_seconds"], route["route_id"]))

    exposure_candidates = [
        route for route in routes
        if route["exposure"]["evidence_coverage"] >= config.routing_low_exposure_confidence_threshold
        and route["exposure"]["time_weighted_average_ug_m3"] is not None
    ]
    lower = (
        min(exposure_candidates, key=lambda route: (
            route["exposure"]["time_weighted_average_ug_m3"],
            route["duration_seconds"], route["distance_m"], route["route_id"],
        ))
        if exposure_candidates else None
    )

    durations = [route["duration_seconds"] for route in routes]
    distances = [route["distance_m"] for route in routes]
    exposure_values = [
        route["exposure"]["time_weighted_average_ug_m3"]
        for route in routes
        if route["exposure"]["time_weighted_average_ug_m3"] is not None
    ]
    duration_min, duration_max = min(durations), max(durations)
    distance_min, distance_max = min(distances), max(distances)
    exposure_min = min(exposure_values) if exposure_values else 0
    exposure_max = max(exposure_values) if exposure_values else 0

    def scale(value: float, minimum: float, maximum: float) -> float:
        return 0 if maximum == minimum else (value - minimum) / (maximum - minimum)

    balanced = min(routes, key=lambda route: (
        fsum((
            config.routing_duration_weight * scale(
                route["duration_seconds"], duration_min, duration_max),
            config.routing_distance_weight * scale(
                route["distance_m"], distance_min, distance_max),
            config.routing_exposure_weight * (
                scale(
                    route["exposure"]["time_weighted_average_ug_m3"],
                    exposure_min, exposure_max,
                ) if route["exposure"]["time_weighted_average_ug_m3"] is not None
                else 1
            ),
        )),
        route["duration_seconds"], route["distance_m"], route["route_id"],
    ))

    for route in routes:
        if not exposure_candidates:
            route["route_class"] = RouteClass.INSUFFICIENT_EVIDENCE
        elif route is lower:
            route["route_class"] = RouteClass.LOWER_EXPOSURE
        elif route is fastest:
            route["route_class"] = RouteClass.FASTEST
        elif route is shortest:
            route["route_class"] = RouteClass.SHORTEST
        elif route is balanced:
            route["route_class"] = RouteClass.BALANCED
        else:
            route["route_class"] = RouteClass.BALANCED

    routes.sort(key=lambda route: (
        route["route_class"] == RouteClass.INSUFFICIENT_EVIDENCE,
        route["duration_seconds"], route["distance_m"], route["route_id"],
    ))
    for rank, route in enumerate(routes, start=1):
        route["rank"] = rank
    return routes
