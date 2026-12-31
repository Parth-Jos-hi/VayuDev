# Stage 12 — Air quality forecasting and ML

**Status / evidence:** Reconstructed from prior forecasting research.

**Objective:** Evaluate forecast feasibility and deploy only validated station-level predictions.

### Work and requirements
- 12.1 recover G1–G4 and F3 research, audit station coverage, hourly gaps, timestamp semantics, units, eligibility and anomalies; retain validated input lineage.
- 12.2 define target pollutant, horizon, cutoff time and minimum history; proposed starting target PM2.5; no forecast when station/series lacks coverage. Choose horizons from research, not arbitrary claims.
- 12.3 chronological train/validation/test splits and rolling-origin backtests; fit preprocessing only on training data; baseline persistence/seasonal models; optional ML only after baseline and leakage checks.
- 12.4 compare MAE/RMSE and coverage, per station and horizon, large errors and transfer across held-out stations; evaluate uncertainty/calibration and missing-data policy; reject underperforming models.
- 12.5 version dataset, model, features and artifacts; no untrusted pickle loading; separate training from serving, publish validated forecasts with issue time, valid time, confidence/interval, model version and explicit observed/forecast label.
- 12.6 optional forecast ingestion job/API, stale or unavailable handling, monitor drift and performance; integrate with recommendations only where validated. No prediction presented as indoor measurements or medical safety guarantee.
- 12.7 test time leakage, chronological split, baseline reproducibility, feature availability, inference contract, model mismatch and fallback. Document no-deploy decision if data insufficient.

### Files and folders (reuse actual equivalents)
- `research/` — retain original G1–G4/F3 artifacts; do not overwrite evidence.
- `backend/app/ml/dataset.py`, `features.py`, `baselines.py`, `evaluation.py`, `training.py` — proposed modules after confirming ML architecture.
- `backend/app/db/models/forecasts.py`, `backend/migrations/versions/` — forecast records only if persistence is needed.
- `backend/app/schemas/forecasts.py`, `backend/app/services/forecast_service.py`, `backend/app/jobs/train_forecast.py`, `predict_air_quality.py` — validated model workflow.
- `backend/app/api/routes/forecasts.py` — forecast endpoint if released.
- `backend/tests/unit/test_forecast_data.py`, `test_forecast_evaluation.py`, `backend/tests/integration/test_forecast_service.py`.

### Completion gate
Baseline comparison and leakage-safe evaluation recorded; models only released if agreed acceptance criteria met; uncertainty and unavailability explicit.

### Learning topics
Time-series forecasting, temporal splits, leakage, baselines, MAE/RMSE, calibration, model lineage, drift.
