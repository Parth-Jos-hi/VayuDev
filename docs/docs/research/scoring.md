# Scoring and recommendation policy

## Implemented policy in the repository

The implementation is in `backend/app/services/scoring/` and its defaults are
in `backend/app/core/config.py`. The 24-hour analytical horizon uses at least
16 hours of covered data for a daily pollutant estimate, one-hour freshness,
hourly/raw interval overlap handling, valid units and quality status. CO and O3
use rolling 8-hour windows with the configured coverage threshold. Unknown or
stale observations do not become zero-valued current evidence.

Venue eligibility is separate from scoring. Restricted, rejected, denied-access,
or location-unavailable venues are excluded; unverified or conditional access
is provisional. The current suitability defaults are environment 0.50,
distance 0.25, access 0.15, and verification 0.10. Recommendation ordering is
deterministic with score, distance and UUID tie-breakers. Confidence is exposed
separately from the suitability score.

The repository has these implemented rules, but the original approval/version
record for the chosen weights was not found in this documentation package. Do
not describe those values as research-approved until that record is recovered
or the project owner explicitly approves the current policy. This audit did not
change the scoring weights or coverage thresholds.

## What the saved research supports

- `research/d1_spatial_coverage_summary.json`: among 2,539 facilities and 37
  eligible stations, 95.63% had a station within 5 km and 99.84% within 10 km.
  The report explicitly says proximity is not AQI accuracy and public access
  was not verified.
- `research/d2_reliability_summary.json`: 111 facilities had no eligible
  station within 5 km; station counts do not establish agreement or freshness.
- `research/d3_measurement_agreement_summary.json`: for historical exact-time
  pairs, median pair mean absolute differences were 68.295 ug/m3 (PM2.5) and
  104.451 ug/m3 (PM10). Sensor calibration was not established.
- `research/d4_distance_difference_summary.json`: distance did not meaningfully
  explain the measured station-pair differences in that sample.
- `research/d5_recommendation_uncertainty_summary.json`: most tested pair
  differences exceeded the exploratory 25 ug/m3 band; these are not official
  AQI thresholds or a calibrated recommendation confidence.
- `research/d6_ranking_stability_summary.json`: historical concentration
  rankings reversed in 73.68% of PM2.5 station pairs at least once (pooled
  reversal rate 3.48% of eligible transitions). This is not a prospective
  destination-ranking validation.
- `research/d7_recommendation_robustness_summary.json`: 1,534/2,539 facilities
  had at least two stations for PM2.5; nearest-vs-mean gap median 25.5 ug/m3.
  Station selection sensitivity is not recommendation accuracy.
- `research/indian_aqi_methodology.json` and
  `research/aqi_readiness_summary.json` retain unresolved methodology items;
  the latter says official AQI eligibility is not verified. The AQI code
  therefore exposes unresolved/category-only cases rather than claiming that
  every result has an exact official index.

## Limits and validation status

### Official methodology cross-check (1 January 2027)

The official CPCB [How AQI is calculated](https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf)
and [About National AQI](https://airquality.cpcb.gov.in/ccr_docs/About_AQI.pdf)
documents confirm these core rules already represented in the implementation:

- Overall AQI needs data for at least three pollutants, including PM2.5 or
  PM10; CPCB says at least 16 hours of data are required for a subindex.
- PM10, PM2.5, NO2, SO2, NH3 and Pb use 24-hour averages; CO and O3 use
  8-hour averages. The real-time dashboard describes running averages.
- CPCB calculates pollutant subindices from concentration breakpoints and the
  overall index is the highest eligible subindex.
- CPCB's table lists CO in mg/m3 and the other pollutants in ug/m3.

This confirms the broad eligibility and averaging design; it does not establish
every detail needed to label every repository result an official CPCB AQI.
The current engine still marks severe open-ended concentrations as
category-only, treats upper 8-hour ozone as unresolved where the CPCB table
footnotes one-hour values, and uses provisional interpolation/rounding for
decimal concentrations. The current observation source's station eligibility
and quality control also remain unverified. Preserve these limitations in API
responses and do not silently change the scoring or AQI policy.


These experiments use historical station observations, not indoor venue
measurements. They do not validate wind/local dispersion, current coverage,
facility access, health safety, or a better venue for a particular person.
Outdoor AQI and route exposure must retain source, time, coverage, confidence,
and limitation information. Missing or stale measurements remain insufficient.

Code and saved research were reviewed on 31 December 2026. The scoring,
recommendation, AQI, confidence and API test groups passed as part of the
864-test full suite (696 unit, 76 API/health, 92 integration). In a dedicated
test database with 2,539 venues and no AQ stations or observations, recommendation
handling correctly returned `insufficient_evidence`; no environmental score was
inferred from missing data. This validates implementation behavior, not the
scientific accuracy, calibration, official AQI eligibility, or suitability of
the configured weights. The existing weight approval/version record remains
unresolved and values were not changed.
