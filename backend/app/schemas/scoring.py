from enum import StrEnum
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, field_validator

from app.core.config import settings
from app.schemas.air_quality import DataSource, Pollutant, SchemaBase
from app.schemas.geospatial import Coordinates, NearbyVenue, SearchInteger
from app.schemas.venues import VenueCategory


Fraction = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
ConcentrationUnit = Literal["µg/m³", "mg/m³"]


class EvidenceStatus(StrEnum):
    AVAILABLE = "available"
    STALE = "stale"
    INSUFFICIENT_COVERAGE = "insufficient_coverage"
    MISSING = "missing"


class AQIStatus(StrEnum):
    NUMERIC = "numeric"
    CATEGORY_ONLY = "category_only"
    INSUFFICIENT_DATA = "insufficient_data"
    UNRESOLVED = "unresolved"


class AQICategory(StrEnum):
    GOOD = "good"
    SATISFACTORY = "satisfactory"
    MODERATELY_POLLUTED = "moderately_polluted"
    POOR = "poor"
    VERY_POOR = "very_poor"
    SEVERE = "severe"


class ConfidenceLevel(StrEnum):
    INSUFFICIENT = "insufficient"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EstimateMethod(StrEnum):
    COLOCATED = "colocated"
    NEAREST = "nearest"
    IDW = "idw"


class EligibilityStatus(StrEnum):
    VERIFIED = "verified"
    PROVISIONAL = "provisional"
    EXCLUDED = "excluded"


class AQIQuery(SchemaBase):
    as_of: AwareDatetime | None = None

    @field_validator("as_of")
    @classmethod
    def validate_as_of(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        # Keep a complete analytical day representable after UTC conversion.
        if value.year < 1970 or value > datetime.now(timezone.utc):
            raise ValueError("as_of must be between 1970 and the current time")
        return value.astimezone(timezone.utc)


class VenueScoreQuery(Coordinates, AQIQuery):
    station_radius_m: SearchInteger = Field(
        default=settings.default_scoring_station_radius_m, ge=1,
        le=settings.geospatial_max_station_radius_m,
    )


class RecommendationQuery(VenueScoreQuery):
    radius_m: SearchInteger = Field(
        default=settings.geospatial_venue_radius_m, ge=1, le=settings.geospatial_max_venue_radius_m,
    )
    category: VenueCategory | None = None
    limit: SearchInteger = Field(
        default=settings.default_scoring_recommendation_limit, ge=1, le=settings.geospatial_max_page_size,
    )


class MeasurementWindow(SchemaBase):
    start: AwareDatetime
    end: AwareDatetime


class PollutantAverage(SchemaBase):
    pollutant: Pollutant
    status: EvidenceStatus
    unit: ConcentrationUnit
    window: MeasurementWindow
    coverage: Fraction = 0
    covered_seconds: Nonnegative = 0
    horizon_coverage: Fraction = 0
    concentration: Nonnegative | None = None
    sensor_id: UUID | None = None
    latest_observation_at: AwareDatetime | None = None
    rejected_observation_count: int = Field(default=0, ge=0)
    accepted_observation_count: int = Field(default=0, ge=0)
    conflicting_seconds: Nonnegative = 0


class PollutantSubIndex(SchemaBase):
    pollutant: Pollutant
    status: AQIStatus
    index: int | None = Field(default=None, ge=0, le=500)
    category: AQICategory | None = None
    lower_bound: int | None = Field(default=None, ge=0, le=500)
    reason: str | None = None


class AQIResult(SchemaBase):
    methodology: Literal["provisional"] = "provisional"
    status: AQIStatus
    index: int | None = Field(default=None, ge=0, le=500)
    category: AQICategory | None = None
    dominant_pollutants: list[Pollutant] = Field(default_factory=list)
    sub_indices: list[PollutantSubIndex] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class StationAQIResponse(SchemaBase):
    station_id: UUID
    source: DataSource
    as_of: AwareDatetime
    horizon: MeasurementWindow
    averages: list[PollutantAverage]
    aqi: AQIResult


class StationEvidence(SchemaBase):
    station_id: UUID
    source: DataSource
    distance_m: Nonnegative
    average: PollutantAverage
    colocated_station_ids: list[UUID]
    contributes_to_estimate: bool
    overlap_with_primary: Fraction | None = None


class SpatialPollutantEstimate(SchemaBase):
    pollutant: Pollutant
    status: EvidenceStatus
    method: EstimateMethod | None = None
    unit: ConcentrationUnit
    concentration: Nonnegative | None = None
    independent_station_count: int = Field(default=0, ge=0)
    observed_min: Nonnegative | None = None
    observed_max: Nonnegative | None = None
    evidence: list[StationEvidence] = Field(default_factory=list)


class ConfidenceFactors(SchemaBase):
    station_count: Fraction
    distance: Fraction
    freshness: Fraction
    quality: Fraction
    temporal_coverage: Fraction
    pollutant_completeness: Fraction
    method: Fraction
    agreement: Fraction


class EnvironmentalConfidence(SchemaBase):
    level: ConfidenceLevel
    score: Fraction | None = None
    factors: ConfidenceFactors | None = None
    limitations: list[str] = Field(default_factory=list)


class VenueEnvironment(SchemaBase):
    horizon: MeasurementWindow
    station_radius_m: int
    estimates: list[SpatialPollutantEstimate]
    confidence: EnvironmentalConfidence
    aqi: AQIResult
    limitations: list[str]


class VenueEligibility(SchemaBase):
    status: EligibilityStatus
    reasons: list[str] = Field(default_factory=list)


class ScoreComponent(SchemaBase):
    factor: Fraction | None
    weight: Fraction
    points: Nonnegative | None


class ScoreComponents(SchemaBase):
    environment: ScoreComponent
    distance: ScoreComponent
    access: ScoreComponent
    verification: ScoreComponent


class VenueScoreResponse(SchemaBase):
    venue_id: UUID
    venue: NearbyVenue | None
    wheelchair: str | None
    as_of: AwareDatetime
    eligibility: VenueEligibility
    environment: VenueEnvironment | None
    score: Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)] | None
    components: ScoreComponents | None
    explanations: list[str]
    limitations: list[str]


class RankedRecommendation(VenueScoreResponse):
    rank: int = Field(ge=1)


class RecommendationResponse(SchemaBase):
    as_of: AwareDatetime
    status: Literal["available", "provisional_only", "insufficient_evidence", "no_eligible_venues"]
    recommendations: list[RankedRecommendation]
    provisional_candidates: list[RankedRecommendation]
    unscored_candidates: list[VenueScoreResponse]
    eligible_count: int = Field(ge=0)
    excluded_count: int = Field(ge=0)
    unscored_count: int = Field(ge=0)
    explanation: str
