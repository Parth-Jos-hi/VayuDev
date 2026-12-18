from datetime import datetime
from uuid import UUID

from app.core.config import Settings
from app.schemas.geospatial import NearbyVenue
from app.schemas.scoring import (
    AQIStatus, EligibilityStatus, ScoreComponent, ScoreComponents,
    VenueEligibility, VenueEnvironment, VenueScoreResponse,
)
from app.schemas.venues import AccessClassification, VerificationStatus, VerificationValue
from app.services.scoring.aqi import pollutant_sub_index


def venue_eligibility(
    access: AccessClassification, verification: VerificationStatus,
    public_access: VerificationValue, *, has_location: bool,
) -> VenueEligibility:
    excluded = []
    if access == "restricted":
        excluded.append("restricted_access")
    if verification == "rejected":
        excluded.append("rejected_verification")
    if public_access == "no":
        excluded.append("public_access_denied")
    if not has_location:
        excluded.append("location_unavailable")
    if excluded:
        return VenueEligibility(status=EligibilityStatus.EXCLUDED, reasons=excluded)

    provisional = []
    if verification != "verified":
        provisional.append("verification_pending")
    if public_access != "yes":
        provisional.append("public_access_unconfirmed")
        if access == "unknown":
            provisional.append("access_classification_unknown")
    if access == "conditional":
        provisional.append("conditional_access")
    return VenueEligibility(
        status=EligibilityStatus.PROVISIONAL if provisional else EligibilityStatus.VERIFIED,
        reasons=provisional,
    )


def _component(factor: float | None, weight: float) -> ScoreComponent:
    return ScoreComponent(factor=factor, weight=weight, points=100 * factor * weight if factor is not None else None)


def score_venue(
    venue_id: UUID, venue: NearbyVenue | None, wheelchair: str | None,
    eligibility: VenueEligibility, environment: VenueEnvironment | None,
    as_of: datetime, config: Settings,
) -> VenueScoreResponse:
    explanations = []
    limitations = []
    score = components = None
    if eligibility.status == EligibilityStatus.EXCLUDED:
        explanations.append("This venue is excluded by the access, verification or location rules.")
    else:
        pm25 = next(item for item in environment.estimates if item.pollutant == "pm25")
        sub_index = pollutant_sub_index("pm25", pm25.concentration, pm25.status)
        environmental_factor = None
        if sub_index.index is not None:
            environmental_factor = 1 - sub_index.index / 500
        elif sub_index.status == AQIStatus.CATEGORY_ONLY:
            environmental_factor = 0.0
        access = (
            0.5 if venue.access_type == "conditional"
            else 1 if venue.public_access_verified == "yes"
            else 0.75 if venue.access_type == "explicitly_permitted"
            else 0
        )
        components = ScoreComponents(
            environment=_component(environmental_factor, config.scoring_environment_weight),
            distance=_component(
                max(0.0, 1 - venue.distance_m / config.scoring_distance_scale_m),
                config.scoring_distance_weight,
            ),
            access=_component(access, config.scoring_access_weight),
            verification=_component(
                1 if venue.verification_status == "verified" else 0,
                config.scoring_verification_weight,
            ),
        )
        if environmental_factor is not None:
            score = min(100, sum(item.points for item in (
                components.environment, components.distance, components.access, components.verification,
            ) if item.points is not None))
            explanations.append(
                f"The outdoor environmental factor uses a 24-hour PM2.5 estimate of "
                f"{pm25.concentration:.1f} {pm25.unit}."
            )
            explanations.append(
                f"The venue is {venue.distance_m:.0f} m away by straight-line distance. "
                f"Access and verification contribute {components.access.points:.1f} and "
                f"{components.verification.points:.1f} points."
            )
        else:
            explanations.append("A suitability score requires fresh PM2.5 evidence with adequate coverage.")
        if eligibility.status == EligibilityStatus.PROVISIONAL:
            explanations.append("Public entry or the venue's access conditions still require confirmation.")
        limitations = environment.limitations + environment.confidence.limitations
    return VenueScoreResponse(
        venue_id=venue_id, venue=venue, wheelchair=wheelchair, as_of=as_of, eligibility=eligibility,
        environment=environment, score=score, components=components,
        explanations=explanations, limitations=limitations,
    )
