from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal
from itertools import pairwise

from app.schemas.air_quality import Pollutant
from app.schemas.scoring import AQICategory, AQIResult, AQIStatus, EvidenceStatus, PollutantSubIndex
from app.services.scoring.aggregation import POLLUTANTS


# CPCB National Air Quality Index, table 3.11. The upper O3 bands have a
# one-hour footnote, so this table stops at the last supported 8-hour endpoint.
BREAKPOINTS: dict[Pollutant, tuple[tuple[int | str, int | str], ...]] = {
    "pm25": ((0, 30), (31, 60), (61, 90), (91, 120), (121, 250)),
    "pm10": ((0, 50), (51, 100), (101, 250), (251, 350), (351, 430)),
    "no2": ((0, 40), (41, 80), (81, 180), (181, 280), (281, 400)),
    "so2": ((0, 40), (41, 80), (81, 380), (381, 800), (801, 1600)),
    "co": ((0, "1.0"), ("1.1", "2.0"), ("2.1", 10), ("10.1", 17), ("17.1", 34)),
    "o3": ((0, 50), (51, 100), (101, 168), (169, 208)),
    "nh3": ((0, 200), (201, 400), (401, 800), (801, 1200), (1201, 1800)),
    "pb": ((0, "0.5"), ("0.6", "1.0"), ("1.1", "2.0"), ("2.1", "3.0"), ("3.1", "3.5")),
}
AQI_BANDS = ((0, 50), (51, 100), (101, 200), (201, 300), (301, 400), (401, 500))
CATEGORIES = tuple(AQICategory)
PM = {"pm25", "pm10"}
ANCHORS = {
    pollutant: tuple(
        (Decimal(edge), index)
        for (lo, hi), (index_lo, index_hi) in zip(bands, AQI_BANDS)
        for edge, index in ((lo, index_lo), (hi, index_hi))
    )
    for pollutant, bands in BREAKPOINTS.items()
}


def aqi_category(index: int) -> AQICategory:
    return next(category for category, (_, upper) in zip(CATEGORIES, AQI_BANDS) if index <= upper)


def pollutant_sub_index(
    pollutant: Pollutant, concentration: float | None, status: EvidenceStatus,
) -> PollutantSubIndex:
    if status != EvidenceStatus.AVAILABLE or concentration is None:
        return PollutantSubIndex(
            pollutant=pollutant, status=AQIStatus.INSUFFICIENT_DATA, reason=status.value,
        )
    value = Decimal(str(concentration))
    if not value.is_finite() or value < 0:
        return PollutantSubIndex(
            pollutant=pollutant, status=AQIStatus.INSUFFICIENT_DATA, reason="invalid_concentration",
        )
    anchors = ANCHORS[pollutant]
    if value > anchors[-1][0]:
        if pollutant == "o3":
            return PollutantSubIndex(
                pollutant=pollutant, status=AQIStatus.UNRESOLVED,
                lower_bound=300, reason="upper_ozone_breakpoints_require_verified_one_hour_method",
            )
        return PollutantSubIndex(
            pollutant=pollutant, status=AQIStatus.CATEGORY_ONLY, category=AQICategory.SEVERE,
            lower_bound=401, reason="open_upper_concentration_breakpoint",
        )

    # Connecting adjacent endpoints keeps sub-indices monotonic at fractional
    # concentrations in the gaps between printed concentration bands.
    for (lower, start), (upper, end) in pairwise(anchors):
        if value <= upper:
            interpolated = start + (end - start) * (value - lower) / (upper - lower)
            index = int(interpolated.to_integral_value(rounding=ROUND_HALF_UP))
            return PollutantSubIndex(
                pollutant=pollutant, status=AQIStatus.NUMERIC,
                index=index, category=aqi_category(index),
            )
    raise AssertionError("AQI anchors must cover every finite concentration below the maximum")


def overall_aqi(sub_indices: Iterable[PollutantSubIndex]) -> AQIResult:
    by_pollutant = {item.pollutant: item for item in sub_indices}
    ordered = [by_pollutant[pollutant] for pollutant in POLLUTANTS if pollutant in by_pollutant]
    usable = [item for item in ordered if item.status != AQIStatus.INSUFFICIENT_DATA]
    if len(usable) < 3 or not any(item.pollutant in PM for item in usable):
        return AQIResult(
            status=AQIStatus.INSUFFICIENT_DATA, sub_indices=ordered,
            limitations=["Overall AQI requires eligible data for at least three pollutants, including PM2.5 or PM10."],
        )

    unresolved = [item for item in usable if item.status == AQIStatus.UNRESOLVED]
    severe = [item for item in usable if item.status == AQIStatus.CATEGORY_ONLY]
    if severe:
        limitations = ["Severe is supported. The available breakpoints do not determine an exact index."]
        if unresolved:
            limitations.append("Upper-range ozone is unresolved and could also contribute to the overall result.")
        return AQIResult(
            status=AQIStatus.CATEGORY_ONLY, category=AQICategory.SEVERE,
            dominant_pollutants=[item.pollutant for item in severe],
            sub_indices=ordered, limitations=limitations,
        )
    if unresolved:
        return AQIResult(
            status=AQIStatus.UNRESOLVED, sub_indices=ordered,
            limitations=["Upper-range eight-hour ozone can affect the overall maximum."],
        )
    indices = [item.index for item in usable if item.index is not None]
    index = max(indices)
    return AQIResult(
        status=AQIStatus.NUMERIC, index=index, category=aqi_category(index),
        dominant_pollutants=[item.pollutant for item in usable if item.index == index],
        sub_indices=ordered,
    )
