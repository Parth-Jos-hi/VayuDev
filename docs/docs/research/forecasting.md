# Forecasting research and Stage 12 gates

Prior research listings include G1 readiness/history/timestamp/gap diagnostics, G2 baseline metrics/rankings, G3 ML comparisons, G4 station transfer and validated hourly series, F3 rolling sensor quality/coverage. Actual results and approved model are unavailable. Recover original summaries before choosing algorithms/horizons.

## Methodology
- Define station, pollutant (PM2.5 proposed starting point), hourly resolution if validated, issue time, valid horizon and data availability cutoff. Preserve gaps, units and source provenance. No retrospective features unavailable at prediction time.
- Use chronological train/validation/test and rolling-origin evaluation; preprocessing fitted on training only. Compare persistence and seasonal/naive baselines first. Optional ML only if evidence supports benefit. Never randomly shuffle time-series data for validation.
- Evaluate MAE, RMSE, coverage and per-station/horizon errors; investigate large errors and missing data. Compare held-out station transfer separately from temporal generalization. Evaluate uncertainty interval coverage if intervals provided; no uncalibrated probability claims.
- Store dataset hash/version, model parameters, feature schema, training cutoff, evaluation windows, metrics, approval and artifact checksum. Do not load untrusted serialized artifacts. Reproducible training separate from serving.
- Gate: agree minimum coverage and acceptable improvement/error/uncertainty using actual research; disable feature if failed. Inference produces issue/valid time, version, pollutant/value/unit, interval or unavailable uncertainty. Distinguish forecast from measured/model-derived current observation. Monitor drift and stale predictions, re-evaluate before replacement.
