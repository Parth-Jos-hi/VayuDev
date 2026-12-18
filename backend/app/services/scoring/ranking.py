from collections import Counter
from datetime import datetime

from app.schemas.scoring import (
    EligibilityStatus, RankedRecommendation, RecommendationResponse, VenueScoreResponse,
)


def rank_recommendations(
    venues: list[VenueScoreResponse], limit: int, as_of: datetime,
) -> RecommendationResponse:
    eligible = [item for item in venues if item.eligibility.status != EligibilityStatus.EXCLUDED]
    scored = [item for item in eligible if item.score is not None]
    unscored = sorted((item for item in eligible if item.score is None), key=lambda item: (
        item.eligibility.status != EligibilityStatus.VERIFIED, item.venue.distance_m, item.venue_id,
    ))
    scored.sort(key=lambda item: (-item.score, item.venue.distance_m, item.venue_id))
    source_by_venue = {}
    for item in scored:
        pm25 = next(estimate for estimate in item.environment.estimates if estimate.pollutant == "pm25")
        sources = tuple(
            (evidence.station_id, evidence.average.sensor_id, evidence.average.window.start,
             evidence.average.window.end)
            for evidence in pm25.evidence if evidence.contributes_to_estimate
        )
        if sources and item.components is not None:
            factor = item.components.environment.factor
            if factor is not None:
                source_by_venue[item.venue_id] = (sources, factor)
    source_counts = Counter(source_by_venue.values())

    def ranked(status: EligibilityStatus) -> list[RankedRecommendation]:
        selected = [item for item in scored if item.eligibility.status == status][:limit]
        results = []
        for rank, item in enumerate(selected, start=1):
            explanations = item.explanations.copy()
            if source_counts[source_by_venue.get(item.venue_id)] > 1:
                explanations.append(
                    "Other candidates share this PM2.5 evidence and receive the same environmental factor."
                )
            results.append(RankedRecommendation.model_validate(
                item.model_dump() | {"explanations": explanations, "rank": rank}
            ))
        return results

    recommendations = ranked(EligibilityStatus.VERIFIED)
    provisional = ranked(EligibilityStatus.PROVISIONAL)
    if recommendations:
        status = "available"
        explanation = "Verified venues are ranked by suitability using the available outdoor PM2.5 evidence."
    elif provisional:
        status = "provisional_only"
        explanation = "Only candidates with unconfirmed access, verification or access conditions could be scored."
    elif eligible:
        status = "insufficient_evidence"
        explanation = "Eligible venues lack enough fresh PM2.5 evidence for ranking."
    else:
        status = "no_eligible_venues"
        explanation = "No venues in the search meet the eligibility rules."
    return RecommendationResponse(
        as_of=as_of, status=status, recommendations=recommendations, provisional_candidates=provisional,
        unscored_candidates=unscored[:limit], eligible_count=len(eligible),
        excluded_count=len(venues) - len(eligible), unscored_count=len(unscored), explanation=explanation,
    )
