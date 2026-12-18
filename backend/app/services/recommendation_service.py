from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import Row

from app.core.config import settings
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.schemas.geospatial import NearbyVenue
from app.schemas.scoring import (
    EligibilityStatus, RecommendationQuery, RecommendationResponse, VenueScoreQuery, VenueScoreResponse,
)
from app.services.scoring.aggregation import analytical_horizon
from app.services.scoring.ranking import rank_recommendations
from app.services.scoring.suitability import score_venue, venue_eligibility
from app.services.venue_service import venue_environments


def _score_candidates(
    air_quality: AirQualityReads, candidates: list[Row], radius_m: int, as_of: datetime,
) -> list[VenueScoreResponse]:
    venues = {}
    eligibility = {}
    for row in candidates:
        has_location = row.latitude is not None and row.longitude is not None
        if has_location:
            venues[row.id] = NearbyVenue.model_validate(row)
        eligibility[row.id] = venue_eligibility(
            row.access_type, row.verification_status, row.public_access_verified, has_location=has_location,
        )
    environments = venue_environments(
        air_quality,
        [venue_id for venue_id, result in eligibility.items() if result.status != EligibilityStatus.EXCLUDED],
        radius_m, analytical_horizon(as_of), as_of,
    )
    return [
        score_venue(
            row.id, venues.get(row.id), row.wheelchair, eligibility[row.id],
            environments.get(row.id), as_of, settings,
        )
        for row in candidates
    ]


def recommend_venues(
    venues: VenueReads, air_quality: AirQualityReads, filters: RecommendationQuery,
) -> RecommendationResponse:
    as_of = filters.as_of or datetime.now(timezone.utc)
    scores = _score_candidates(
        air_quality, venues.recommendation_candidates(filters), filters.station_radius_m, as_of,
    )
    return rank_recommendations(scores, filters.limit, as_of)


def venue_suitability(
    venues: VenueReads, air_quality: AirQualityReads, venue_id: UUID, filters: VenueScoreQuery,
) -> VenueScoreResponse:
    as_of = filters.as_of or datetime.now(timezone.utc)
    venue = venues.scoring_venue(venue_id, filters)
    if venue is None:
        raise LookupError("Venue not found")
    return _score_candidates(air_quality, [venue], filters.station_radius_m, as_of)[0]
