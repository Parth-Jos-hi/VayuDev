from collections import defaultdict
from datetime import datetime
from math import fsum

from app.core.config import Settings
from app.db.models.air_quality import AirQualityStation
from app.db.repositories.air_quality_reads import AirQualityReads
from app.schemas.scoring import EvidenceStatus, ConfidenceLevel
from app.services.air_quality_reads import scoring_station_averages
from app.services.routing.geometry import expanded_route_bounds, haversine_m, line_distance_m
from app.services.scoring.aggregation import POLLUTANTS, analytical_horizon
from app.services.scoring.confidence import environmental_confidence
from app.services.scoring.spatial_estimation import (
    StationMatch, estimate_pollutant, station_groups,
)


def _sample_estimate(
    latitude: float,
    longitude: float,
    stations: list[AirQualityStation],
    averages: dict,
    groups_cache: dict,
    radius_m: int,
    config: Settings,
):
    matches = []
    for station in stations:
        distance = haversine_m(latitude, longitude, station.latitude, station.longitude)
        if distance <= radius_m:
            matches.append(StationMatch(station.id, station.source, distance))
    nearby_ids = {match.station_id for match in matches}
    group_key = tuple(sorted(nearby_ids))
    if group_key not in groups_cache:
        pairs = [
            (station.id, other.id)
            for index, station in enumerate(stations)
            for other in stations[index + 1:]
            if station.id in nearby_ids
            and other.id in nearby_ids
            and haversine_m(station.latitude, station.longitude,
                            other.latitude, other.longitude) <= config.scoring_station_colocation_m
        ]
        groups_cache[group_key] = station_groups(nearby_ids, pairs)
    estimates = [
        estimate_pollutant(pollutant, matches, averages, groups_cache[group_key], config)
        for pollutant in POLLUTANTS
    ]
    return estimates, len(matches)


def calculate_route_exposure(
    repository: AirQualityReads,
    geometry: list[list[float]],
    route_distance_m: float,
    route_duration_seconds: float,
    as_of: datetime,
    config: Settings,
) -> dict:
    if route_distance_m <= 0 or len(geometry) < 2:
        raise ValueError("Route geometry and distance must be valid")

    south, north, west, east = expanded_route_bounds(
        geometry, config.routing_station_radius_m,
    )
    stations = repository.stations_in_bounds(south, north, west, east)
    station_ids = {station.id for station in stations}
    horizon = analytical_horizon(as_of)
    averages = scoring_station_averages(repository, station_ids, horizon, as_of)

    # Sampled chords can be shorter than the original winding route.
    sampled_distance = line_distance_m(geometry)
    segments = []
    groups_cache = {}
    for index in range(1, len(geometry)):
        start = geometry[index - 1]
        end = geometry[index]
        segment_distance = haversine_m(start[1], start[0], end[1], end[0])
        if segment_distance == 0:
            continue
        midpoint = [
            start[0] + (end[0] - start[0]) / 2,
            start[1] + (end[1] - start[1]) / 2,
        ]
        estimates, match_count = _sample_estimate(
            midpoint[1], midpoint[0], stations, averages,
            groups_cache, config.routing_station_radius_m, config,
        )
        pm25 = next(item for item in estimates if item.pollutant == "pm25")
        confidence = environmental_confidence(
            estimates, as_of, config.routing_station_radius_m, config,
        )
        duration = route_duration_seconds * segment_distance / sampled_distance
        concentration = pm25.concentration if pm25.status == EvidenceStatus.AVAILABLE else None
        segments.append({
            "distance_m": segment_distance,
            "duration_seconds": duration,
            "pm25_concentration_ug_m3": concentration,
            "pm25_status": pm25.status,
            "station_count": match_count,
            "_confidence_score": confidence.score,
        })

    covered = [segment for segment in segments if segment["pm25_concentration_ug_m3"] is not None]
    covered_duration = fsum(segment["duration_seconds"] for segment in covered)
    total_duration = fsum(segment["duration_seconds"] for segment in segments)
    missing_duration = max(0.0, total_duration - covered_duration)
    proxy = fsum(
        segment["pm25_concentration_ug_m3"] * segment["duration_seconds"]
        for segment in covered
    ) if covered else None
    time_average = proxy / covered_duration if proxy is not None and covered_duration > 0 else None
    coverage = covered_duration / total_duration if total_duration > 0 else 0.0
    scores = [
        segment["_confidence_score"]
        for segment in segments
        if segment["_confidence_score"] is not None
    ]
    average_score = fsum(scores) / len(scores) if scores else None

    if coverage < config.routing_low_exposure_confidence_threshold or not covered:
        confidence_level = ConfidenceLevel.INSUFFICIENT
    elif average_score is not None and average_score >= config.scoring_high_confidence:
        confidence_level = ConfidenceLevel.HIGH
    elif average_score is not None and average_score >= config.scoring_medium_confidence:
        confidence_level = ConfidenceLevel.MEDIUM
    else:
        confidence_level = ConfidenceLevel.LOW

    limitations = [
        "PM2.5 exposure is an outdoor-concentration proxy, not inhaled dose.",
        "Segment duration is approximated from route distance and provider total duration.",
        "No result represents indoor air quality or a health-safety claim.",
    ]
    if coverage < 1:
        limitations.append("Some route segments lacked usable environmental evidence.")
    if not station_ids:
        limitations.append("No fixed monitoring stations were found near the route.")

    for segment in segments:
        segment.pop("_confidence_score", None)
    return {
        "proxy_ug_m3_seconds": proxy,
        "time_weighted_average_ug_m3": time_average,
        "evidence_coverage": coverage,
        "covered_duration_seconds": covered_duration,
        "missing_duration_seconds": missing_duration,
        "confidence": confidence_level,
        "confidence_score": average_score,
        "segments": segments,
        "limitations": limitations,
    }
