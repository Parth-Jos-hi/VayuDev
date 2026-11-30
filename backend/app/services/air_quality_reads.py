from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import Row

from app.core.config import settings
from app.db.models.air_quality import AirQualitySensor, AirQualityStation
from app.db.repositories.air_quality_reads import AirQualityReads
from app.schemas.air_quality import (
    AirQualityPage, FreshnessCoverageResponse, LatestObservationResponse, Pollutant,
)
from app.schemas.geospatial import Availability, GeospatialObservation, NearbyStationQuery, StationContext


def require_station(repository: AirQualityReads, station_id: UUID) -> AirQualityStation:
    station = repository.station(station_id)
    if station is None:
        raise LookupError("Air quality station not found")
    return station


def observation_age(period_end: datetime, now: datetime) -> tuple[int, bool]:
    age = (now - period_end).total_seconds()
    return int(age), 0 <= age <= settings.air_quality_freshness_seconds


def station_coverage(
    repository: AirQualityReads, page: AirQualityPage, now: datetime | None = None
) -> list[FreshnessCoverageResponse]:
    now = now or datetime.now(timezone.utc)
    coverage = []
    for station_id, first, latest, count in repository.coverage(page, now):
        age, is_fresh = observation_age(latest, now) if latest is not None else (None, False)
        coverage.append(FreshnessCoverageResponse(
            station_id=station_id,
            first_measurement_at=first,
            latest_measurement_at=latest,
            age_seconds=age,
            is_fresh=is_fresh,
            measurement_count=count,
        ))
    return coverage


def geospatial_observation(row: Row, now: datetime) -> GeospatialObservation:
    observation = LatestObservationResponse.model_validate(row)
    age, is_fresh = observation_age(observation.period_end, now)
    return GeospatialObservation(**observation.model_dump(), age_seconds=age, is_fresh=is_fresh)


def pollutant_coverage(
    requested: list[Pollutant], observations: Iterable[GeospatialObservation],
) -> tuple[Availability, list[Pollutant]]:
    observed = set()
    fresh = set()
    for observation in observations:
        observed.add(observation.pollutant)
        if observation.is_fresh:
            fresh.add(observation.pollutant)
    missing = [pollutant for pollutant in requested if pollutant not in observed]
    if not requested or len(missing) == len(requested):
        return Availability.MISSING_POLLUTANT_DATA, missing
    if missing:
        return Availability.INSUFFICIENT_COVERAGE, missing
    if fresh.issuperset(requested):
        return Availability.RECENT, missing
    return Availability.STALE, missing


def station_context(
    station: AirQualityStation, distance_m: float, sensors: list[AirQualitySensor],
    observations: list[GeospatialObservation] | None, pollutants: list[Pollutant],
) -> StationContext:
    availability, missing = (None, None)
    if observations is not None:
        availability, missing = pollutant_coverage(pollutants, observations)
    return StationContext(
        id=station.id,
        name=station.name,
        latitude=station.latitude,
        longitude=station.longitude,
        distance_m=distance_m,
        is_active=station.is_active,
        sensors=sensors,
        observations=observations,
        availability=availability,
        missing_pollutants=missing,
    )


def nearby_stations(
    repository: AirQualityReads, filters: NearbyStationQuery, now: datetime | None = None,
) -> list[StationContext]:
    now = now or datetime.now(timezone.utc)
    rows = repository.nearby(filters)
    station_ids = {station.id for station, _ in rows}
    pollutants = [filters.pollutant] if filters.pollutant is not None else None
    sensors_by_station = defaultdict(list)
    for sensor in repository.sensors_for_stations(station_ids, pollutants):
        sensors_by_station[sensor.station_id].append(sensor)
    observations_by_station = defaultdict(list)
    if filters.include_observations:
        for row in repository.latest_for_stations(station_ids, pollutants, now):
            observations_by_station[row.station_id].append(geospatial_observation(row, now))
    return [
        station_context(
            station,
            distance,
            sensors_by_station[station.id],
            observations_by_station[station.id] if filters.include_observations else None,
            pollutants if pollutants is not None else list(dict.fromkeys(
                sensor.pollutant for sensor in sensors_by_station[station.id]
            )),
        )
        for station, distance in rows
    ]
