# Stage 6 — Scoring and recommendation engine

**Status / evidence:** Deterministic AQI, aggregation, spatial estimation, confidence, suitability, ranking and API implementation exists. The current policy is implemented but its approval/version record is not established by the new research-policy document. Historical research supports caution and does not prove current accuracy or indoor conditions. Tests were not run for this audit.

**Objective:** Rank suitable candidate venues transparently using known evidence and user preferences.

### Work and requirements
- 6.1 eligibility is separate from ranking. Restricted, rejected, explicitly denied, or unlocated venues are excluded; unverified or uncertain access is provisional. Existing implementation is in `backend/app/services/scoring/suitability.py`.
- 6.2 existing default suitability weights are environment 0.50, distance 0.25, access 0.15 and verification 0.10 in `backend/app/core/config.py`. The original policy approval/version is not present in the current scoring research note; keep the code values unchanged until that record is recovered or approved.
- 6.3 deterministic ranking, stable tie-breaks, explanations and separate environmental confidence are implemented in `backend/app/services/scoring/ranking.py` and `backend/app/services/scoring/confidence.py`.
- 6.4 model user preferences (travel radius, facility needs, accessibility) without collecting unnecessary sensitive health data. Hours uncertain if absent/unparseable. Air-quality and route signals are optional until Stages 7–8.
- 6.5 test edge cases, normalization, weight validation, missing evidence, rank stability, restricted venues and reproducibility; document score is not a medical safety guarantee.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/scoring.py` — request/result and explanation contracts.
- `backend/app/services/scoring/` — pure AQI, aggregation, spatial estimation, confidence, suitability and ranking policy.
- `backend/app/services/recommendation_service.py` — retrieval and ranking orchestration.
- `backend/app/core/config.py` — existing weights, thresholds and data windows; no separate config module is needed.
- `backend/app/api/recommendations.py` and `backend/app/api/venues.py` — recommendation and venue score endpoints.
- `backend/tests/unit/test_aqi.py`, `test_air_quality_aggregation.py`, `test_spatial_estimation.py`, `test_confidence.py`, `test_venue_scoring.py`, `test_recommendation_ranking.py`, `test_recommendation_service.py`, `backend/tests/integration/test_scoring.py`, and `backend/tests/api/test_scoring_api.py`.

### Completion gate
Core deterministic ranking, explicit missing/stale states and explanations are implemented. Research files `research/d1`–`d7` show spatial uncertainty and historical ranking reversals; they do not validate destination or indoor air. `research/indian_aqi_methodology.json` and `research/aqi_readiness_summary.json` still mark official CPCB equivalence/eligibility unresolved. The implementation's policy record and current tests require owner review/run before marking the stage fully validated.

### Learning topics
Normalization, weighted scoring, uncertainty, invariants, deterministic ranking, policy versioning.
