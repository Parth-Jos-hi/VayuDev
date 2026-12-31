# Air quality research and Stage 8 implementation gates

Prior project research covered provider endpoints/provenance, Delhi stations and sensor validation, hourly gaps and recovery, refresh/request budgets, incremental ingestion, pollutant consistency, Indian AQI eligibility and severe boundary policies. Only filenames and discussion excerpts are available here; do not infer outcomes, counts, thresholds or verified provider availability. Retrieve actual research summaries before coding.

## Provider evaluation
| Provider | Intended role | Required checks |
|---|---|---|
| CPCB via data.gov.in | Official-source observational feed where available | Exact resource ID, API auth, station coverage, pagination, pollutant identifiers, time semantics, min/max/avg meaning, missing markers, refresh interval, access limits, license |
| OpenAQ | Station/sensor observations and historical series where validated | Sensor metadata, original provider provenance, timestamp intervals, units, coverage, gaps, rate limits, overlapping stations |
| Open-Meteo | Modeled supplementary context where suitable | Model source, spatial resolution, forecast/analysis distinction, units, timestamps, attribution and permitted usage |

Reference starting points (not live-verified in this package): https://www.data.gov.in/ ; https://cpcb.nic.in/ ; https://docs.openaq.org/ ; https://open-meteo.com/en/docs/air-quality-api . Verify current contracts and official methodology before implementation.

## CPCB API manual checklist
1. Recover earlier `stage-07-cpcb-api-research.txt` if available. Identify dataset/resource API from catalog; do not confuse catalog UUID with resource ID. Use authorized API key from environment; redact key from URL/logs.
2. Query `format=json`, `limit=100`, `filters[state]=Uttarakhand`, `filters[pollutant_id]=PM2.5` as previously discussed; also query Delhi separately. Confirm filter syntax, response counts/offset behavior, actual stations and all pollutants. Do not claim results without running the checks.
3. Compare repeated snapshots over time: source `last_update`, timezone, station identity, pollutant_min/max/avg fields and meaning, missing/NA/non-numeric, negative/zero, duplicate records, unit metadata. Do not assume hourly observations or 24h averages without documented evidence.
4. Confirm historical endpoint or lack thereof, source freshness, quota and coverage; record redacted raw samples, expected vs actual response, timestamps and failure behavior. Validate source attribution and terms.
5. Choose role: primary, cross-check, supplemental or unavailable with explicit reason. Do not block Stage 8 on routing provider.

## Normalization, QC and incremental pipeline
Separate physical station from provider station and sensor identity; validate mapping manually where ambiguous. Preserve source timestamps, interval, original and normalized units, retrieval time, revision/provenance, observation type. UTC storage; IST display. Reject or quarantine invalid values; zero is not automatically missing or valid. Distinguish missing hours, late arrival, conflicting republished data and provider failure. Source-specific overlap window and watermark; durable upsert/checkpoint; recover gaps under budget. Never fill gaps with invented observations. Estimate refresh cadence from real source behavior and request budget, record retries and pagination audit.

## Indian AQI policy
Recover `indian_aqi_methodology.json`, boundary test outputs, station eligibility and coverage summaries. Verify current official CPCB breakpoint table, units and averaging windows, pollutant set and minimum pollutant/PM eligibility, required coverage (including previously researched 16-hour and 8-hour issues), rounding and severe-boundary treatment. Version table and tests. Subindex interpolation within a validated interval is generally a linear mapping: I = ((I_hi - I_lo)/(C_hi - C_lo)) × (C - C_lo) + I_lo; implement exact official boundary/rounding conventions only after verification. Overall AQI normally uses maximum eligible pollutant subindex subject to methodology requirements; if incomplete, mark partial/unavailable rather than fabricate. Do not infer AQI from a single instantaneous PM value or combine unmatched station/time measurements. CO unit conversions and ozone windows need explicit checks; no unapproved gas conversion. Compare calculated and source-reported values as separate fields with methodology lineage.

## Spatial context and uncertainty
Recover D1–D7 coverage, reliability, station-pair agreement, distance bins, recommendation uncertainty/rank stability and robustness research. Station distance is not indoor exposure; no exact street-level claims from sparse stations. Establish max station distance/freshness and confidence policy from validated evidence, not guessed numbers. If no eligible station, show unavailable or labeled modeled context. Route exposure requires validated spatial/temporal sampling and route geometry; separate future enhancement, no claim of safest route.

## Research completion artifact
For each check record provider, endpoint (redacted), parameters, UTC check time, expected and actual, evidence filename, pass/fail/blocked, limitation, decision and reviewer. Implement only accepted policy; tests cover edge boundaries, missing data, timezone, stale records, API failures and idempotency. Live checks remain manual unless explicitly authorized.
