from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from math import fsum
from uuid import UUID

from app.core.config import Settings
from app.schemas.air_quality import DataSource, Pollutant
from app.schemas.scoring import EvidenceStatus, EstimateMethod, SpatialPollutantEstimate, StationEvidence
from app.services.scoring.aggregation import AggregatedPollutant, Interval, concentration_unit


@dataclass(frozen=True)
class StationMatch:
    station_id: UUID
    source: DataSource
    distance_m: float


def station_groups(
    station_ids: Iterable[UUID], colocated_pairs: Iterable[tuple[UUID, UUID]],
) -> dict[UUID, UUID]:
    parents = {station_id: station_id for station_id in station_ids}

    def root(station_id: UUID) -> UUID:
        while parents[station_id] != station_id:
            parents[station_id] = parents[parents[station_id]]
            station_id = parents[station_id]
        return station_id

    for left, right in colocated_pairs:
        first, second = sorted((root(left), root(right)))
        parents[second] = first
    return {station_id: root(station_id) for station_id in parents}


def _overlap(first: tuple[Interval, ...], second: tuple[Interval, ...]) -> float:
    i = j = 0
    shared = 0.0
    while i < len(first) and j < len(second):
        a, b = first[i], second[j]
        shared += max(0, (min(a[1], b[1]) - max(a[0], b[0])).total_seconds())
        if a[1] <= b[1]:
            i += 1
        else:
            j += 1
    duration = max(
        fsum((end - start).total_seconds() for start, end in first),
        fsum((end - start).total_seconds() for start, end in second),
    )
    return min(1, shared / duration) if duration else 0


def estimate_pollutant(
    pollutant: Pollutant, matches: list[StationMatch],
    averages: dict[UUID, dict[Pollutant, AggregatedPollutant]],
    groups: dict[UUID, UUID], config: Settings, *, use_idw: bool = False,
) -> SpatialPollutantEstimate:
    by_group: dict[UUID, list[StationMatch]] = defaultdict(list)
    for item in matches:
        by_group[groups[item.station_id]].append(item)

    available = []
    other_evidence = []
    for members in by_group.values():
        def preference(match: StationMatch) -> tuple[bool, bool, bool, float, float, float, UUID]:
            average = averages[match.station_id][pollutant].average
            recent = average.latest_observation_at is not None and average.status != EvidenceStatus.STALE
            return (
                average.status != EvidenceStatus.AVAILABLE, not recent, match.distance_m != 0,
                -average.coverage,
                -average.latest_observation_at.timestamp() if average.latest_observation_at else float("inf"),
                match.distance_m, match.station_id,
            )

        match = min(members, key=preference)
        average = averages[match.station_id][pollutant].average
        if average.status == EvidenceStatus.MISSING:
            continue
        evidence = StationEvidence(
            station_id=match.station_id, source=match.source, distance_m=match.distance_m,
            average=average, contributes_to_estimate=False,
            colocated_station_ids=sorted(item.station_id for item in members if item != match),
        )
        if average.status == EvidenceStatus.AVAILABLE:
            available.append(evidence)
        else:
            other_evidence.append(evidence)

    unit = concentration_unit(pollutant)
    other_evidence.sort(key=lambda item: (item.distance_m, item.station_id))
    if not available:
        status = EvidenceStatus.MISSING
        if any(item.average.status == EvidenceStatus.INSUFFICIENT_COVERAGE for item in other_evidence):
            status = EvidenceStatus.INSUFFICIENT_COVERAGE
        elif other_evidence:
            status = EvidenceStatus.STALE
        return SpatialPollutantEstimate(
            pollutant=pollutant, status=status, unit=unit,
            evidence=other_evidence,
        )

    available.sort(key=lambda item: (item.distance_m, item.station_id))
    primary = available[0]
    primary_intervals = averages[primary.station_id][pollutant].intervals
    comparable = []
    for item in available:
        intervals = averages[item.station_id][pollutant].intervals
        item.overlap_with_primary = 1 if item is primary else _overlap(primary_intervals, intervals)
        if item.overlap_with_primary >= config.scoring_min_period_overlap:
            comparable.append(item)

    values = [item.average.concentration for item in comparable]
    low, high = min(values), max(values)
    if primary.distance_m == 0:
        method = EstimateMethod.COLOCATED
    elif use_idw and len(comparable) >= 2:
        method = EstimateMethod.IDW
    else:
        method = EstimateMethod.NEAREST

    primary.contributes_to_estimate = True
    concentration = primary.average.concentration
    if method == EstimateMethod.IDW:
        # Scaling by the nearest distance gives the same normalized IDW
        # weights and avoids overflow when the nearest source is very close.
        weights = [(primary.distance_m / item.distance_m) ** config.scoring_idw_power for item in comparable]
        total_weight = fsum(weights)
        concentration = high * min(1, fsum(
            (value / high) * (weight / total_weight) for value, weight in zip(values, weights)
        )) if high else 0
        for item in comparable:
            item.contributes_to_estimate = True
    return SpatialPollutantEstimate(
        pollutant=pollutant, status=EvidenceStatus.AVAILABLE, unit=unit, method=method,
        concentration=concentration, independent_station_count=len(comparable),
        observed_min=low, observed_max=high, evidence=available + other_evidence,
    )
