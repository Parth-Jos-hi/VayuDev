from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import fsum, isfinite
from uuid import UUID

from app.core.config import Settings
from app.schemas.air_quality import Pollutant
from app.schemas.scoring import ConcentrationUnit, EvidenceStatus, MeasurementWindow, PollutantAverage


ONE_HOUR = timedelta(hours=1)
EIGHT_HOURS = 8 * ONE_HOUR
DAY = 24 * ONE_HOUR
MIN_DAY_SECONDS = 16 * 3600
ROLLING_POLLUTANTS = {"co", "o3"}
POLLUTANTS: tuple[Pollutant, ...] = ("pm25", "pm10", "no2", "so2", "co", "o3", "nh3", "pb")

Interval = tuple[datetime, datetime]
Segment = tuple[datetime, datetime, float]


@dataclass(frozen=True)
class Observation:
    value: float
    unit: str
    period_start: datetime
    period_end: datetime
    aggregation_type: str
    quality_status: str


@dataclass(frozen=True)
class AggregatedPollutant:
    average: PollutantAverage
    intervals: tuple[Interval, ...] = ()


def analytical_horizon(as_of: datetime) -> MeasurementWindow:
    if as_of.utcoffset() is None:
        raise ValueError("as_of must include a timezone")
    end = as_of.astimezone(timezone.utc)
    return MeasurementWindow(start=end - DAY, end=end)


def concentration_unit(pollutant: Pollutant) -> ConcentrationUnit:
    return "mg/m³" if pollutant == "co" else "µg/m³"


def valid_concentration(value: float, unit: str, pollutant: Pollutant) -> bool:
    normalized = unit.lower().replace("μ", "u").replace("µ", "u").replace("³", "3")
    normalized = normalized.replace("^", "").replace(" ", "")
    expected = "mg/m3" if pollutant == "co" else "ug/m3"
    return not isinstance(value, bool) and isfinite(value) and value >= 0 and normalized == expected


def _segments(
    observations: Iterable[Observation], pollutant: Pollutant, horizon: MeasurementWindow,
) -> tuple[list[Segment], int, int, float]:
    events: dict[datetime, list[tuple[int, float, int]]] = defaultdict(list)
    seen = set()
    rejected = 0
    for item in observations:
        if (
            item.period_start.utcoffset() is None or item.period_end.utcoffset() is None
            or item.period_end <= item.period_start
            or item.period_end - item.period_start > ONE_HOUR
            or item.period_end > horizon.end or item.period_end <= horizon.start
            or item.aggregation_type not in ("raw", "hourly") or item.quality_status != "valid"
            or not valid_concentration(item.value, item.unit, pollutant)
        ):
            rejected += 1
            continue
        priority = 0 if item.aggregation_type == "hourly" else 1
        key = (item.period_start, item.period_end, priority, item.value)
        if key in seen:
            continue
        seen.add(key)
        events[max(item.period_start, horizon.start)].append((priority, item.value, 1))
        events[item.period_end].append((priority, item.value, -1))

    active: tuple[Counter[float], Counter[float]] = (Counter(), Counter())
    segments = []
    conflicting_seconds = 0.0
    previous = horizon.start
    for instant, changes in sorted(events.items()):
        selected = active[0] or active[1]
        if previous < instant and len(selected) == 1:
            segments.append((previous, instant, next(iter(selected))))
        elif len(selected) > 1:
            conflicting_seconds += (instant - previous).total_seconds()
        for priority, value, delta in changes:
            counts = active[priority]
            counts[value] += delta
            if not counts[value]:
                del counts[value]
        previous = instant
    return segments, len(seen), rejected, conflicting_seconds


def _window_average(
    segments: list[Segment], window: MeasurementWindow,
) -> tuple[float, float | None, tuple[Interval, ...]]:
    intervals: list[Interval] = []
    weighted: list[tuple[float, float]] = []
    for start, end, value in segments:
        start, end = max(start, window.start), min(end, window.end)
        if start < end:
            weighted.append((value, (end - start).total_seconds()))
            if intervals and intervals[-1][1] == start:
                intervals[-1] = (intervals[-1][0], end)
            else:
                intervals.append((start, end))
    duration = fsum(seconds for _, seconds in weighted)
    peak = max((value for value, _ in weighted), default=0)
    mean = peak * min(1, fsum(
        (value / peak) * (seconds / duration) for value, seconds in weighted
    )) if peak else (0.0 if duration else None)
    return duration, mean, tuple(intervals)


def aggregate_pollutant(
    pollutant: Pollutant, observations_by_sensor: dict[UUID, list[Observation]],
    previous_by_sensor: dict[UUID, datetime], horizon: MeasurementWindow,
    as_of: datetime, config: Settings,
) -> AggregatedPollutant:
    rolling = pollutant in ROLLING_POLLUTANTS
    current_window = (
        MeasurementWindow(start=horizon.end - EIGHT_HOURS, end=horizon.end) if rolling else horizon
    )
    unit = concentration_unit(pollutant)
    results = []
    for sensor_id in observations_by_sensor.keys() | previous_by_sensor.keys():
        segments, accepted, rejected, conflicting_seconds = _segments(
            observations_by_sensor.get(sensor_id, []), pollutant, horizon,
        )
        covered, concentration, intervals = _window_average(segments, horizon)
        horizon_coverage = covered / DAY.total_seconds()
        latest = segments[-1][1] if segments else previous_by_sensor.get(sensor_id)
        window = current_window
        sufficient = covered >= MIN_DAY_SECONDS
        if rolling:
            earliest_end = horizon.start + EIGHT_HOURS
            # Keep complete source hours together when the request falls
            # between observations, and still consider the horizon edges.
            rolling_ends = {earliest_end, horizon.end}
            if segments:
                source_end = segments[-1][1]
                while source_end >= earliest_end:
                    rolling_ends.add(source_end)
                    source_end -= ONE_HOUR
            windows = [
                MeasurementWindow(start=end - EIGHT_HOURS, end=end)
                for end in sorted(rolling_ends)
            ]
            candidates = [(window, *_window_average(segments, window)) for window in windows]
            qualified = [
                item for item in candidates if item[1] >= EIGHT_HOURS.total_seconds() * config.scoring_eight_hour_coverage
            ]
            if qualified:
                window, covered, concentration, intervals = max(
                    qualified, key=lambda item: (item[2], item[1], item[0].end),
                )
            else:
                window, covered, concentration, intervals = max(
                    candidates, key=lambda item: (item[1], item[0].end),
                )
            sufficient = sufficient and bool(qualified)

        status = EvidenceStatus.MISSING
        if latest is not None and as_of - latest > timedelta(seconds=config.air_quality_freshness_seconds):
            status = EvidenceStatus.STALE
        elif sufficient:
            status = EvidenceStatus.AVAILABLE
        elif latest is not None or accepted or rejected:
            status = EvidenceStatus.INSUFFICIENT_COVERAGE
        average = PollutantAverage(
            pollutant=pollutant, status=status, unit=unit, window=window,
            coverage=covered / (window.end - window.start).total_seconds(),
            covered_seconds=covered, horizon_coverage=horizon_coverage,
            concentration=concentration if sufficient else None, sensor_id=sensor_id,
            latest_observation_at=latest, rejected_observation_count=rejected,
            accepted_observation_count=accepted, conflicting_seconds=conflicting_seconds,
        )
        results.append(AggregatedPollutant(average, intervals))
    if not results:
        return AggregatedPollutant(PollutantAverage(
            pollutant=pollutant, status=EvidenceStatus.MISSING, unit=unit, window=current_window,
        ))

    def preference(result: AggregatedPollutant) -> tuple[bool, bool, float, datetime, int]:
        average = result.average
        latest = average.latest_observation_at or datetime.min.replace(tzinfo=timezone.utc)
        return (
            average.status == EvidenceStatus.AVAILABLE,
            as_of - latest <= timedelta(seconds=config.air_quality_freshness_seconds),
            average.coverage, latest,
            -average.sensor_id.int,
        )

    return max(results, key=preference)
