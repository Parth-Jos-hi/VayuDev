from datetime import datetime
from statistics import mean

from app.core.config import Settings
from app.schemas.scoring import (
    ConfidenceFactors, ConfidenceLevel, EnvironmentalConfidence,
    EstimateMethod, EvidenceStatus, SpatialPollutantEstimate,
)
from app.services.scoring.aggregation import POLLUTANTS


def environmental_confidence(
    estimates: list[SpatialPollutantEstimate], as_of: datetime,
    radius_m: int, config: Settings,
) -> EnvironmentalConfidence:
    pm25 = next(item for item in estimates if item.pollutant == "pm25")
    if pm25.status != EvidenceStatus.AVAILABLE:
        return EnvironmentalConfidence(
            level=ConfidenceLevel.INSUFFICIENT,
            limitations=[f"Current PM2.5 evidence is {pm25.status.value.replace('_', ' ')}."],
        )

    contributors = [item for item in pm25.evidence if item.contributes_to_estimate]
    spread = pm25.observed_max - pm25.observed_min
    threshold = config.scoring_pm25_disagreement_ug_m3
    count = pm25.independent_station_count
    factors = ConfidenceFactors(
        station_count=min(count / 3, 1),
        distance=mean(1 - min(item.distance_m / radius_m, 1) for item in contributors),
        freshness=mean(
            1 - min((as_of - item.average.latest_observation_at).total_seconds()
                    / config.air_quality_freshness_seconds, 1)
            for item in contributors
        ),
        quality=mean(
            item.average.accepted_observation_count
            / (item.average.accepted_observation_count + item.average.rejected_observation_count)
            * item.average.covered_seconds
            / (item.average.covered_seconds + item.average.conflicting_seconds)
            for item in contributors
        ),
        temporal_coverage=mean(item.average.coverage for item in contributors),
        pollutant_completeness=sum(item.status == EvidenceStatus.AVAILABLE for item in estimates)
        / len(POLLUTANTS),
        method=1 if pm25.method == EstimateMethod.COLOCATED else 0.75,
        agreement=1 - min(spread / threshold, 1) if count >= 2 else 0,
    )
    score = mean(factors.model_dump().values())
    if score >= config.scoring_high_confidence:
        level = ConfidenceLevel.HIGH
    elif score >= config.scoring_medium_confidence:
        level = ConfidenceLevel.MEDIUM
    else:
        level = ConfidenceLevel.LOW

    limitations = []
    if count == 1:
        level = ConfidenceLevel.LOW
        limitations.append("Only one independent station has comparable PM2.5 evidence.")
    elif spread >= threshold:
        level = ConfidenceLevel.MEDIUM if level == ConfidenceLevel.HIGH else ConfidenceLevel.LOW
        limitations.append("Nearby independent stations report materially different PM2.5 concentrations.")
    if any(item.colocated_station_ids for item in pm25.evidence):
        limitations.append("Co-located station records count as one source of evidence.")
    if any(item.average.conflicting_seconds for item in contributors):
        limitations.append("Conflicting measurements reduced usable PM2.5 coverage.")
    if any(item.overlap_with_primary is not None and
           item.overlap_with_primary < config.scoring_min_period_overlap for item in pm25.evidence):
        limitations.append("Some nearby measurements cover different periods and were excluded from the comparison.")
    if pm25.method == EstimateMethod.IDW:
        limitations.append("Inverse distance weighting is experimental.")
    return EnvironmentalConfidence(level=level, score=score, factors=factors, limitations=limitations)
