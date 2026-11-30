from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BeforeValidator, ConfigDict, Field

from app.core.config import settings
from app.schemas.air_quality import LatestObservationResponse, Pollutant, SchemaBase, SensorResponse
from app.schemas.venues import AccessClassification, VenueCategory, VerificationStatus, VerificationValue


def reject_boolean(value: object) -> object:
    if isinstance(value, bool):
        raise ValueError("Expected a number")
    return value


Latitude = Annotated[float, BeforeValidator(reject_boolean), Field(ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, BeforeValidator(reject_boolean), Field(ge=-180, le=180, allow_inf_nan=False)]
SearchInteger = Annotated[int, BeforeValidator(reject_boolean)]


class Coordinates(SchemaBase):
    latitude: Latitude
    longitude: Longitude


class SpatialPage(SchemaBase):
    limit: SearchInteger = Field(
        default=settings.geospatial_page_size, ge=1, le=settings.geospatial_max_page_size
    )
    offset: SearchInteger = Field(default=0, ge=0, le=settings.geospatial_max_offset)


class VenueAirQualityQuery(SchemaBase):
    station_radius_m: SearchInteger = Field(
        default=settings.geospatial_station_radius_m, ge=1, le=settings.geospatial_max_station_radius_m
    )
    station_limit: SearchInteger = Field(
        default=settings.geospatial_stations_per_venue, ge=1, le=settings.geospatial_max_stations_per_venue
    )
    pollutant: Pollutant | None = None


class NearbyVenueQuery(Coordinates, SpatialPage, VenueAirQualityQuery):
    radius_m: SearchInteger = Field(
        default=settings.geospatial_venue_radius_m, ge=1, le=settings.geospatial_max_venue_radius_m
    )
    category: VenueCategory | None = None
    access_type: AccessClassification | None = None
    verification_status: VerificationStatus | None = None
    include_air_quality: bool = False


class NearbyStationQuery(Coordinates, SpatialPage):
    radius_m: SearchInteger = Field(
        default=settings.geospatial_station_radius_m, ge=1, le=settings.geospatial_max_station_radius_m
    )
    pollutant: Pollutant | None = None
    include_observations: bool = False


class Availability(StrEnum):
    RECENT = "recent"
    STALE = "stale"
    MISSING_POLLUTANT_DATA = "missing_pollutant_data"
    INSUFFICIENT_COVERAGE = "insufficient_coverage"
    NO_ELIGIBLE_STATION = "no_eligible_station"
    LOCATION_UNAVAILABLE = "location_unavailable"


class GeospatialObservation(LatestObservationResponse):
    age_seconds: int = Field(ge=0)
    is_fresh: bool


class StationContext(Coordinates):
    id: UUID
    name: str | None
    distance_m: float = Field(ge=0)
    is_active: bool
    sensors: list[SensorResponse]
    observations: list[GeospatialObservation] | None
    availability: Availability | None
    missing_pollutants: list[Pollutant] | None


class VenueAirQualityContext(SchemaBase):
    venue_id: UUID
    coordinates: Coordinates | None
    station_radius_m: int
    nearest_station_id: UUID | None
    nearest_station_distance_m: float | None = Field(ge=0)
    requested_pollutants: list[Pollutant]
    missing_pollutants: list[Pollutant]
    availability: Availability
    stations: list[StationContext]


class NearbyVenue(Coordinates):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str | None
    category: VenueCategory
    access_type: AccessClassification
    verification_status: VerificationStatus
    public_access_verified: VerificationValue
    distance_m: float = Field(ge=0)
    air_quality: VenueAirQualityContext | None = None
