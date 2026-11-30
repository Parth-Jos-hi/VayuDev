from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import groupby
from typing import cast
from uuid import UUID

from app.core.config import settings
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.schemas.air_quality import Pollutant
from app.schemas.geospatial import (
    Availability, Coordinates, NearbyVenue, NearbyVenueQuery, StationContext,
    VenueAirQualityContext, VenueAirQualityQuery,
)
from app.services.air_quality_reads import geospatial_observation, pollutant_coverage, station_context


def select_context_stations(stations: list[StationContext], limit: int) -> list[StationContext]:
    """Select evidence for different pollutants, with distance breaking ties."""
    remaining = stations.copy()
    selected = []
    covered = set()
    fresh = set()

    def evidence(station: StationContext) -> tuple[int, int]:
        observations = station.observations or []
        new_pollutants = {item.pollutant for item in observations} - covered
        new_fresh = {item.pollutant for item in observations if item.is_fresh} - fresh
        return len(new_pollutants), len(new_fresh)

    # The repository supplies distance and UUID order, so max preserves it for ties.
    for _ in range(min(limit, len(remaining))):
        station = max(remaining, key=evidence)
        remaining.remove(station)
        selected.append(station)
        for observation in station.observations or []:
            covered.add(observation.pollutant)
            if observation.is_fresh:
                fresh.add(observation.pollutant)
    return sorted(selected, key=lambda station: (station.distance_m, station.id))


def venue_contexts(
    repository: AirQualityReads, venues: dict[UUID, Coordinates | None],
    filters: VenueAirQualityQuery, now: datetime | None = None,
) -> dict[UUID, VenueAirQualityContext]:
    now = now or datetime.now(timezone.utc)
    pollutants = (
        [filters.pollutant] if filters.pollutant is not None
        else cast(list[Pollutant], settings.supported_pollutants)
    )
    venue_ids = [venue_id for venue_id, point in venues.items() if point is not None]
    stations_by_venue = defaultdict(list)
    if venue_ids:
        rows = repository.venue_station_candidates(
            venue_ids, filters.station_radius_m, filters.station_limit, pollutants,
            now, now - timedelta(seconds=settings.air_quality_freshness_seconds),
        )
        sensors_by_station = defaultdict(list)
        for sensor in repository.sensors_for_stations({row[1].id for row in rows}, None):
            sensors_by_station[sensor.station_id].append(sensor)
        for (venue_id, _), station_rows in groupby(rows, key=lambda row: (row.venue_id, row[1].id)):
            matches = list(station_rows)
            _, station, distance = matches[0][:3]
            observations = [
                geospatial_observation(row, now) for row in matches
                if row.sensor_id is not None
            ]
            stations_by_venue[venue_id].append(station_context(
                station, distance, sensors_by_station[station.id], observations, pollutants,
            ))

    contexts = {}
    for venue_id, point in venues.items():
        candidates = stations_by_venue[venue_id]
        nearest = candidates[0] if candidates else None
        stations = select_context_stations(candidates, filters.station_limit)
        if point is None:
            availability, missing = Availability.LOCATION_UNAVAILABLE, pollutants
        elif not stations:
            availability, missing = Availability.NO_ELIGIBLE_STATION, pollutants
        else:
            availability, missing = pollutant_coverage(
                pollutants, (item for station in stations for item in station.observations or []),
            )
        contexts[venue_id] = VenueAirQualityContext(
            venue_id=venue_id,
            coordinates=point,
            station_radius_m=filters.station_radius_m,
            nearest_station_id=nearest.id if nearest else None,
            nearest_station_distance_m=nearest.distance_m if nearest else None,
            requested_pollutants=pollutants,
            missing_pollutants=missing,
            availability=availability,
            stations=stations,
        )
    return contexts


def nearby_venues(
    venue_reads: VenueReads, air_quality_reads: AirQualityReads, filters: NearbyVenueQuery,
) -> list[NearbyVenue]:
    venues = [NearbyVenue.model_validate(row) for row in venue_reads.nearby(filters)]
    if filters.include_air_quality:
        points = {
            venue.id: Coordinates(latitude=venue.latitude, longitude=venue.longitude)
            for venue in venues
        }
        contexts = venue_contexts(air_quality_reads, points, filters)
        for venue in venues:
            venue.air_quality = contexts[venue.id]
    return venues


def venue_air_quality(
    venue_reads: VenueReads, air_quality_reads: AirQualityReads,
    venue_id: UUID, filters: VenueAirQualityQuery,
) -> VenueAirQualityContext:
    point = venue_reads.coordinates(venue_id)
    if point is None:
        raise LookupError("Venue not found")
    coordinates = None
    if point.latitude is not None and point.longitude is not None:
        coordinates = Coordinates(latitude=point.latitude, longitude=point.longitude)
    return venue_contexts(air_quality_reads, {venue_id: coordinates}, filters)[venue_id]
