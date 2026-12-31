# Stage 6 — Scoring and recommendation engine

**Status / evidence:** Stage name supported by prior discussions.

**Objective:** Rank suitable candidate venues transparently using known evidence and user preferences.

### Work and requirements
- 6.1 retrieve original scoring policy if available; define eligibility separately from ranking. Explicit restriction/incompatible access must not be recommended as open public access; unknown access is labeled and handled conservatively.
- 6.2 normalize component scores for distance, access, facility evidence, hours and confidence. Weights, thresholds and missing-data policy are versioned configuration; do not invent research-approved numbers.
- 6.3 deterministic ranking, stable tie-break, score explanations, confidence separate from score; use Stage 5 candidate retrieval and avoid unbounded candidate sets.
- 6.4 model user preferences (travel radius, facility needs, accessibility) without collecting unnecessary sensitive health data. Hours uncertain if absent/unparseable. Air-quality and route signals are optional until Stages 7–8.
- 6.5 test edge cases, normalization, weight validation, missing evidence, rank stability, restricted venues and reproducibility; document score is not a medical safety guarantee.

### Files and folders (reuse actual equivalents)
- `backend/app/schemas/recommendations.py` — request/result and explanation contracts.
- `backend/app/services/scoring_service.py` — pure scoring policy.
- `backend/app/services/recommendation_service.py` — retrieval and ranking orchestration.
- `backend/app/core/scoring_config.py` — versioned weights/defaults if configuration warrants a separate module.
- `backend/app/api/routes/recommendations.py` — recommendation endpoint.
- `backend/tests/unit/test_scoring.py`, `backend/tests/integration/test_recommendations.py`, `backend/tests/api/test_recommendations.py`.

### Completion gate
Deterministic ranking, validated policy and transparent explanation; missing data never becomes fabricated positive evidence.

### Learning topics
Normalization, weighted scoring, uncertainty, invariants, deterministic ranking, policy versioning.
