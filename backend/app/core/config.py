from datetime import date
import math
from typing import Annotated

from pydantic import BeforeValidator, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


DEFAULT_AIR_QUALITY_HIGH_CONCENTRATION_LIMITS = {
    "pm25": 1000.0,
    "pm10": 1000.0,
    "no2": 2000.0,
    "so2": 2000.0,
    "co": 100.0,
    "o3": 2500.0,
    "nh3": 2000.0,
    "pb": 30.0,
}
MAX_INGESTION_BATCH_SIZE = 1000


def reject_scoring_boolean(value: object) -> object:
    if isinstance(value, bool):
        raise ValueError("Expected a number")
    return value


ScoringInteger = Annotated[int, BeforeValidator(reject_scoring_boolean)]
ScoringFraction = Annotated[
    float, BeforeValidator(reject_scoring_boolean), Field(ge=0, le=1, allow_inf_nan=False)
]
ScoringPositive = Annotated[
    float, BeforeValidator(reject_scoring_boolean), Field(gt=0, allow_inf_nan=False)
]


class Settings(BaseSettings):
    name: str = "VayuDev"
    version: str = "0.1"
    debug: bool = Field(default=False)
    environment: str = Field(default="development")

    database_url: SecretStr
    supabase_url: str
    supabase_jwt_issuer: str
    supabase_jwks_url: str

    # OpenAQ credentials and HTTP behavior
    openaq_api_key: SecretStr | None = None
    openaq_base_url: str = "https://api.openaq.org"
    openaq_http_timeout_seconds: float = Field(default=30.0, gt=0)
    openaq_max_retries: int = Field(default=3, ge=0)
    openaq_retry_backoff_seconds: float = Field(default=1.0, ge=0)
    openaq_page_limit: int = Field(default=100, gt=0, le=1000)
    openaq_max_request_budget: int = Field(default=1000, gt=0)
    openaq_requests_per_minute: int = Field(default=40, ge=1, le=60)

    # The default region is Delhi, but every boundary can be changed by
    # environment variables without changing application code.
    study_region_south: float = Field(default=28.40, ge=-90, le=90)
    study_region_north: float = Field(default=28.90, ge=-90, le=90)
    study_region_west: float = Field(default=76.80, ge=-180, le=180)
    study_region_east: float = Field(default=77.35, ge=-180, le=180)

    supported_pollutants: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["pm25", "pm10"]
    )
    air_quality_historical_start: date = date(2026, 10, 1)
    air_quality_historical_end: date = date(2026, 11, 1)

    # Operational limits and freshness rules
    ingestion_batch_size: int = Field(
        default=500,
        gt=0,
        le=MAX_INGESTION_BATCH_SIZE,
    )
    air_quality_freshness_seconds: int = Field(default=3600, gt=0)
    incremental_overlap_seconds: int = Field(default=900, ge=0)
    air_quality_high_concentration_limits: dict[str, float] = Field(
        default_factory=lambda: DEFAULT_AIR_QUALITY_HIGH_CONCENTRATION_LIMITS.copy()
    )

    geospatial_venue_radius_m: int = Field(default=5000, gt=0)
    geospatial_max_venue_radius_m: int = Field(default=25000, gt=0)
    geospatial_station_radius_m: int = Field(default=10000, gt=0)
    geospatial_max_station_radius_m: int = Field(default=30000, gt=0)
    geospatial_page_size: int = Field(default=20, gt=0)
    geospatial_max_page_size: int = Field(default=100, gt=0)
    geospatial_max_offset: int = Field(default=10000, ge=0)
    geospatial_stations_per_venue: int = Field(default=3, gt=0)
    geospatial_max_stations_per_venue: int = Field(default=10, gt=0)

    scoring_station_radius_m: ScoringInteger | None = Field(default=None, gt=0)
    scoring_recommendation_limit: ScoringInteger | None = Field(default=None, gt=0)
    scoring_distance_scale_m: ScoringInteger = Field(default=5000, gt=0)
    scoring_eight_hour_coverage: ScoringFraction = Field(default=0.75, gt=0)
    scoring_min_period_overlap: ScoringFraction = Field(default=0.5, gt=0)
    scoring_station_colocation_m: ScoringPositive = 100
    scoring_idw_power: ScoringPositive = Field(default=2, le=10)
    scoring_medium_confidence: ScoringFraction = 0.5
    scoring_high_confidence: ScoringFraction = 0.8
    scoring_pm25_disagreement_ug_m3: ScoringPositive = 50
    scoring_environment_weight: ScoringFraction = 0.50
    scoring_distance_weight: ScoringFraction = 0.25
    scoring_access_weight: ScoringFraction = 0.15
    scoring_verification_weight: ScoringFraction = 0.10

    # Stage 7 pollution-aware routing
    valhalla_base_url: str = "https://valhalla1.openstreetmap.de"
    valhalla_http_timeout_seconds: float = Field(default=30.0, gt=0)
    valhalla_max_retries: int = Field(default=2, ge=0, le=5)
    valhalla_retry_backoff_seconds: float = Field(default=0.5, ge=0)
    valhalla_max_request_budget: int = Field(default=20, gt=0)
    routing_sample_interval_m: int = Field(default=100, ge=10, le=1000)
    routing_max_samples_per_route: int = Field(default=500, ge=2, le=5000)
    routing_station_radius_m: int = Field(default=5000, gt=0)
    routing_low_exposure_confidence_threshold: ScoringFraction = Field(default=0.5)
    routing_duration_weight: ScoringFraction = Field(default=0.35)
    routing_exposure_weight: ScoringFraction = Field(default=0.45)
    routing_distance_weight: ScoringFraction = Field(default=0.20)

    # Stage 7 initial agentic AI (OpenAI-compatible chat completions)
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_http_timeout_seconds: float = Field(default=30.0, gt=0)
    llm_max_retries: int = Field(default=1, ge=0, le=3)
    llm_max_tool_calls: int = Field(default=5, ge=1, le=10)

    @property
    def default_scoring_station_radius_m(self) -> int:
        return self.scoring_station_radius_m or min(5000, self.geospatial_max_station_radius_m)

    @property
    def default_scoring_recommendation_limit(self) -> int:
        return self.scoring_recommendation_limit or min(10, self.geospatial_max_page_size)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("openaq_base_url")
    @classmethod
    def validate_openaq_base_url(cls, value: str) -> str:
        value = value.rstrip("/")
        if not value.startswith(("http://", "https://")):
            raise ValueError("OPENAQ_BASE_URL must start with http:// or https://")
        return value

    @field_validator("valhalla_base_url", "llm_base_url")
    @classmethod
    def validate_stage7_urls(cls, value: str) -> str:
        value = value.rstrip("/")
        if not value.startswith(("http://", "https://")):
            raise ValueError("Stage 7 provider URLs must start with http:// or https://")
        return value

    @field_validator("supported_pollutants", mode="before")
    @classmethod
    def parse_supported_pollutants(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip().lower() for item in value.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip().lower() for item in value if str(item).strip()]
        return value

    @field_validator("supported_pollutants")
    @classmethod
    def validate_supported_pollutants(cls, value: list[str]) -> list[str]:
        allowed = {"pm25", "pm10", "no2", "so2", "co", "o3", "nh3", "pb"}
        invalid = sorted(set(value) - allowed)
        if invalid:
            raise ValueError(
                f"Unsupported air quality pollutants: {', '.join(invalid)}"
            )
        return list(dict.fromkeys(value))

    @field_validator(
        "air_quality_high_concentration_limits",
        mode="before",
    )
    @classmethod
    def reject_boolean_high_limits(cls, value: object) -> object:
        if isinstance(value, dict) and any(
            isinstance(limit, bool) for limit in value.values()
        ):
            raise ValueError("High concentration limits cannot be boolean")
        return value

    @field_validator("air_quality_high_concentration_limits")
    @classmethod
    def validate_high_concentration_limits(
        cls,
        value: dict[str, float],
    ) -> dict[str, float]:
        unknown = set(value) - set(DEFAULT_AIR_QUALITY_HIGH_CONCENTRATION_LIMITS)
        if unknown:
            raise ValueError(
                f"Unknown pollutants in high concentration limits: "
                f"{', '.join(sorted(unknown))}"
            )

        limits = DEFAULT_AIR_QUALITY_HIGH_CONCENTRATION_LIMITS | value
        if any(
            isinstance(limit, bool)
            or not math.isfinite(limit)
            or limit < 0
            for limit in limits.values()
        ):
            raise ValueError(
                "High concentration limits must be finite and nonnegative"
            )
        return limits

    @model_validator(mode="after")
    def validate_geospatial_limits(self) -> "Settings":
        for field, maximum in (
            ("geospatial_venue_radius_m", "geospatial_max_venue_radius_m"),
            ("geospatial_station_radius_m", "geospatial_max_station_radius_m"),
            ("geospatial_page_size", "geospatial_max_page_size"),
            ("geospatial_stations_per_venue", "geospatial_max_stations_per_venue"),
        ):
            if getattr(self, field) > getattr(self, maximum):
                raise ValueError(f"{field.upper()} cannot exceed {maximum.upper()}")
        return self

    @model_validator(mode="after")
    def validate_scoring(self) -> "Settings":
        if self.default_scoring_station_radius_m > self.geospatial_max_station_radius_m:
            raise ValueError("SCORING_STATION_RADIUS_M exceeds GEOSPATIAL_MAX_STATION_RADIUS_M")
        if self.default_scoring_recommendation_limit > self.geospatial_max_page_size:
            raise ValueError("SCORING_RECOMMENDATION_LIMIT exceeds GEOSPATIAL_MAX_PAGE_SIZE")
        if not 0 < self.scoring_medium_confidence < self.scoring_high_confidence <= 1:
            raise ValueError("Scoring confidence thresholds must increase within (0, 1]")
        weights = (
            self.scoring_environment_weight, self.scoring_distance_weight,
            self.scoring_access_weight, self.scoring_verification_weight,
        )
        if not math.isclose(sum(weights), 1, rel_tol=0, abs_tol=1e-9):
            raise ValueError("Scoring weights must sum to one")
        return self

    @model_validator(mode="after")
    def validate_routing_weights(self) -> "Settings":
        weights = (
            self.routing_duration_weight,
            self.routing_exposure_weight,
            self.routing_distance_weight,
        )
        if not math.isclose(sum(weights), 1, rel_tol=0, abs_tol=1e-9):
            raise ValueError("Routing weights must sum to one")
        return self

    @model_validator(mode="after")
    def validate_study_region_and_dates(self) -> "Settings":
        if self.study_region_north <= self.study_region_south:
            raise ValueError(
                "STUDY_REGION_NORTH must be greater than STUDY_REGION_SOUTH"
            )
        if self.study_region_east <= self.study_region_west:
            raise ValueError(
                "STUDY_REGION_EAST must be greater than STUDY_REGION_WEST"
            )
        if self.air_quality_historical_end < self.air_quality_historical_start:
            raise ValueError(
                "AIR_QUALITY_HISTORICAL_END must not precede "
                "AIR_QUALITY_HISTORICAL_START"
            )
        return self


settings = Settings()
