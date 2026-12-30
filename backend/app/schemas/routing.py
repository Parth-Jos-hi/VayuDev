from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal
from uuid import UUID, uuid4

from pydantic import AwareDatetime, Field, field_validator, model_validator

from app.schemas.air_quality import Pollutant
from app.schemas.geospatial import Coordinates
from app.schemas.scoring import ConfidenceLevel, EvidenceStatus
from app.schemas.air_quality import SchemaBase


class RouteClass(StrEnum):
    FASTEST = "fastest"
    SHORTEST = "shortest"
    LOWER_EXPOSURE = "lower_exposure"
    BALANCED = "balanced"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class LineString(SchemaBase):
    type: Literal["LineString"] = "LineString"
    coordinates: list[list[float]] = Field(min_length=2)


class RouteQuery(SchemaBase):
    origin: Coordinates
    destination: Coordinates
    alternatives: int = Field(default=2, ge=0, le=5)
    as_of: AwareDatetime | None = None
    sample_interval_m: int | None = Field(default=None, ge=10, le=1000)

    @field_validator("as_of")
    @classmethod
    def validate_as_of(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.year < 1970 or value > datetime.now(timezone.utc):
            raise ValueError("as_of must be between 1970 and the current time")
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def validate_distinct_points(self) -> "RouteQuery":
        if self.origin == self.destination:
            raise ValueError("Origin and destination must be different coordinates")
        return self


class RouteSegmentEstimate(SchemaBase):
    distance_m: float = Field(ge=0)
    duration_seconds: float = Field(ge=0)
    pm25_concentration_ug_m3: float | None = Field(default=None, ge=0)
    pm25_status: EvidenceStatus | None = None
    station_count: int = Field(default=0, ge=0)


class RouteEvidence(SchemaBase):
    pollutant: Pollutant
    status: EvidenceStatus
    concentration_ug_m3: float | None = Field(default=None, ge=0)
    independent_station_count: int = Field(default=0, ge=0)


class PollutionExposure(SchemaBase):
    proxy_ug_m3_seconds: float | None = Field(default=None, ge=0)
    time_weighted_average_ug_m3: float | None = Field(default=None, ge=0)
    evidence_coverage: float = Field(ge=0, le=1)
    covered_duration_seconds: float = Field(ge=0)
    missing_duration_seconds: float = Field(ge=0)
    confidence: ConfidenceLevel
    confidence_score: float | None = Field(default=None, ge=0, le=1)
    evidence: list[RouteEvidence] = Field(default_factory=list)
    segments: list[RouteSegmentEstimate] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class RankedRoute(SchemaBase):
    route_id: UUID = Field(default_factory=uuid4)
    rank: int = Field(ge=1)
    route_class: RouteClass
    distance_m: float = Field(ge=0)
    duration_seconds: float = Field(ge=0)
    geometry: LineString
    exposure: PollutionExposure
    explanation: str


class RouteResponse(SchemaBase):
    as_of: AwareDatetime
    origin: Coordinates
    destination: Coordinates
    travel_mode: Literal["pedestrian"] = "pedestrian"
    provider: str = "valhalla"
    routes: list[RankedRoute]
    lowest_exposure_route_id: UUID | None = None
    fastest_route_id: UUID | None = None
    shortest_route_id: UUID | None = None
    limitations: list[str] = Field(default_factory=list)
