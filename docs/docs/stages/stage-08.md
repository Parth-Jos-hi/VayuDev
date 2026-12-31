# Stage 8 — Air quality agent and data pipeline

**Status / evidence:** Planned in prior discussions; extensive research filenames available.

**Objective:** Ingest reliable pollutant readings and contextualize recommendations with provenance, freshness and uncertainty.

### Work and requirements
- 8.1 audit research and decide provider roles: official CPCB/data.gov.in observations, OpenAQ station/sensor historical and live observations subject to source validation, Open-Meteo modeled air quality as clearly labeled supplementary data. Confirm API access, terms, resource IDs, units and temporal semantics; never embed keys.
- 8.2 model stations, sensors, observations, source identifiers and ingestion runs; store source timestamps and retrieval time separately, normalized units plus original metadata, unique source observation identity. Station mapping and duplicate/conflict policy must account for providers republishing the same physical station.
- 8.3 implement adapters with pagination, filters, request budget, timeout/backoff and schema checks. CPCB research: test Uttarakhand and Delhi coverage separately; filters[state]=Uttarakhand and filters[pollutant_id]=PM2.5, format=json, limit=100 are prior proposed query parameters, not evidence of complete coverage or hourly history. Inspect pollutant IDs, timestamps, missing/NA, min/max/avg, station coordinates and pagination. Do not interpret average as instant measurement or reconstruct hourly series without evidence.
- 8.4 scheduled incremental ingestion with overlap, deduplication, checkpoint only after durable writes, per-source failure handling and staleness; backfill separately, budget and monitor API calls. Preserve raw/provenance where licensed, avoid secrets in logs.
- 8.5 quality: canonical pollutant/unit mapping (PM2.5, PM10, NO2, SO2, CO, O3 and other supported pollutants); validate negatives/nonfinite, suspicious zero, time zones, duplicate/conflicting observations, missing intervals, station and sensor eligibility, temporal anomalies. Never silently replace missing values with zero or mix modeled and measured observations.
- 8.6 implement Indian AQI subindices using verified CPCB methodology and versioned breakpoint table, averaging windows and minimum coverage; check pollutant eligibility, PM requirement, boundary/severe policy and unit conversions. Return partial/unavailable where criteria fail. Provider-supplied AQI and calculated AQI are distinct. No arbitrary extrapolation; verify official methodology before freezing policy.
- 8.7 map nearby stations to venue/user context, report distance, freshness, observation type and confidence. Outdoor station readings are not indoor venue readings. Avoid unsupported point-level precision or exposure claims; do not recommend polluted routes as objectively safest without evidence. Route exposure enhancement is conditional on validated route and spatial/temporal coverage.
- 8.8 integrate air-quality context with ranking without making routing availability a hard dependency; add current/station/history endpoints, cache and stale/unavailable states.
- 8.9 unit tests for boundary values, eligibility, UTC/IST conversion, missing data, freshness, units, provider errors, deduplication and station matching; integration tests for checkpoints/rollback and API contracts; manual API research validation with redacted sample results.

### Files and folders (reuse actual equivalents)
- `backend/app/integrations/cpcb.py`, `openaq.py`, `openmeteo.py` — provider-specific adapters.
- `backend/app/db/models/air_quality.py` — proposed station/sensor/observation/run models; `backend/migrations/versions/` — incremental migration.
- `backend/app/schemas/air_quality.py` — normalized and public contracts.
- `backend/app/services/air_quality_ingestion.py`, `air_quality_quality.py`, `aqi_service.py`, `air_quality_service.py` — ingestion, validation, AQI, spatial context.
- `backend/app/jobs/ingest_air_quality.py` — incremental/scheduled job; backfill mode only if needed.
- `backend/app/core/air_quality_config.py` — source and methodology configuration; nonsecret policy version.
- `backend/app/api/routes/air_quality.py`, `backend/app/services/recommendation_service.py` — API and contextual ranking.
- `backend/tests/unit/test_aqi.py`, `test_air_quality_providers.py`, `test_air_quality_quality.py`, `backend/tests/integration/test_air_quality_ingestion.py`, `backend/tests/api/test_air_quality.py`.

### Completion gate
Validated provider contracts; idempotent ingestion; AQI boundary/coverage checks; stale/missing explicit; provenance retained; routing unavailable does not block air context.

### Learning topics
API pagination, time series, units, temporal aggregation, AQI interpolation, provenance, caching, scheduled ETL, uncertainty.
