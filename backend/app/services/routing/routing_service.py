from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.clients.valhalla import ValhallaClient
from app.core.config import settings
from app.core.exceptions import InvalidProviderResponse
from app.db.repositories.air_quality_reads import AirQualityReads
from app.schemas.routing import (
    LineString, PollutionExposure, RankedRoute, RouteQuery, RouteResponse,
)
from app.services.routing.exposure import calculate_route_exposure
from app.services.routing.geometry import (
    decode_polyline, line_distance_m, sample_line,
)
from app.services.routing.ranking import rank_routes


def _parse_trip(trip: object) -> dict | None:
    if not isinstance(trip, dict):
        return None
    summary = trip.get("summary")
    legs = trip.get("legs")
    if not isinstance(summary, dict) or not isinstance(legs, list) or not legs:
        return None
    length_km = summary.get("length")
    duration_seconds = summary.get("time")
    if not isinstance(length_km, (int, float)) or length_km <= 0:
        return None
    if not isinstance(duration_seconds, (int, float)) or duration_seconds <= 0:
        return None
    all_coordinates = []
    for leg in legs:
        if not isinstance(leg, dict):
            continue
        shape = leg.get("shape")
        if not isinstance(shape, str) or not shape:
            raise InvalidProviderResponse("Valhalla route is missing valid encoded geometry")
        all_coordinates.extend(decode_polyline(shape, 6))
    if len(all_coordinates) < 2:
        raise InvalidProviderResponse("Valhalla route geometry must contain at least two points")

    coordinates = []
    for point in all_coordinates:
        if not coordinates or point != coordinates[-1]:
            coordinates.append(point)
    if len(coordinates) < 2:
        raise InvalidProviderResponse("Valhalla route geometry is empty after validation")
    return {
        "distance_m": float(length_km) * 1000,
        "duration_seconds": float(duration_seconds),
        "geometry": coordinates,
    }


def compare_routes(
    repository: AirQualityReads,
    filters: RouteQuery,
) -> RouteResponse:
    as_of = filters.as_of or datetime.now(timezone.utc)
    client = ValhallaClient()
    try:
        payload = client.route(
            filters.origin.latitude,
            filters.origin.longitude,
            filters.destination.latitude,
            filters.destination.longitude,
            filters.alternatives,
        )
    finally:
        client.close()

    candidates = []
    trip = payload.get("trip")
    if not isinstance(trip, dict):
        raise InvalidProviderResponse("Valhalla response is missing the main trip")
    parsed_main = _parse_trip(trip)
    if parsed_main is not None:
        candidates.append(parsed_main)
    alternates = payload.get("alternates", [])
    if isinstance(alternates, list):
        for alternate in alternates:
            if not isinstance(alternate, dict):
                continue
            parsed = _parse_trip(alternate.get("trip"))
            if parsed is not None:
                candidates.append(parsed)
    if not candidates:
        raise InvalidProviderResponse("Valhalla returned no usable routes")

    interval = filters.sample_interval_m or settings.routing_sample_interval_m
    prepared = []
    for candidate in candidates:
        geometry_distance = line_distance_m(candidate["geometry"])
        if geometry_distance <= 0:
            continue
        samples = sample_line(
            candidate["geometry"], interval, settings.routing_max_samples_per_route,
        )
        exposure_data = calculate_route_exposure(
            repository,
            samples,
            geometry_distance,
            candidate["duration_seconds"],
            as_of,
            settings,
        )
        exposure_data["segments"] = [
            {
                **segment,
                "pm25_status": None
                if segment["pm25_status"] is None
                else segment["pm25_status"].value,
            }
            for segment in exposure_data["segments"]
        ]
        exposure = PollutionExposure.model_validate(
            exposure_data | {"evidence": []}
        )
        prepared.append({
            "route_id": uuid4(),
            "distance_m": candidate["distance_m"],
            "duration_seconds": candidate["duration_seconds"],
            "geometry": LineString(coordinates=candidate["geometry"]),
            "exposure": exposure.model_dump(),
        })

    ranked = rank_routes(prepared, settings)
    route_responses = []
    for route in ranked:
        route_responses.append(RankedRoute.model_validate(
            route | {
                "exposure": PollutionExposure.model_validate(route["exposure"]),
                "explanation": _route_explanation(route),
            }
        ))

    fastest = min(route_responses, key=lambda route: (route.duration_seconds, route.distance_m))
    shortest = min(route_responses, key=lambda route: (route.distance_m, route.duration_seconds))
    lower_candidates = [
        route for route in route_responses
        if route.exposure.evidence_coverage >= settings.routing_low_exposure_confidence_threshold
        and route.exposure.time_weighted_average_ug_m3 is not None
    ]
    lower = min(
        lower_candidates,
        key=lambda route: (
            route.exposure.time_weighted_average_ug_m3,
            route.duration_seconds,
            route.distance_m,
        ),
    ) if lower_candidates else None

    limitations = [
        "Routes and exposure estimates are for pedestrian travel planning.",
        "Real endpoint availability and provider data may change.",
    ]
    return RouteResponse(
        as_of=as_of,
        origin=filters.origin,
        destination=filters.destination,
        routes=route_responses,
        lowest_exposure_route_id=lower.route_id if lower else None,
        fastest_route_id=fastest.route_id,
        shortest_route_id=shortest.route_id,
        limitations=limitations,
    )


def _route_explanation(route: dict) -> str:
    exposure = route["exposure"]
    average = exposure["time_weighted_average_ug_m3"]
    coverage = exposure["evidence_coverage"]
    parts = [
        f"{route['distance_m'] / 1000:.2f} km",
        f"{route['duration_seconds'] / 60:.1f} minutes",
    ]
    if average is not None:
        parts.append(
            f"estimated time-weighted outdoor PM2.5 {average:.1f} µg/m³"
        )
    parts.append(f"{coverage:.0%} environmental evidence coverage")
    return "Route comparison: " + ", ".join(parts) + "."
