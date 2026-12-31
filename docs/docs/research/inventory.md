# Research inventory and evidence recovery

Available terminal listing shows the following filename families in `research/`. This is an index of prior work, not a summary of results. No raw research files or datasets included in the ZIP. Recover actual artifacts in the repository or older project chat before setting implementation policy; do not repeat completed experiments unless validation is stale or absent.

| Theme | Representative existing artifacts / filename prefixes | Related stage |
|---|---|---|
| Venue discovery and access | delhi_boundary.geojson, delhi_facilities.json, facility_access_records.csv, facility_classified.csv, duplicate_candidates.csv, vayudev_master_facilities.csv | 3/4/9 |
| Routing | batch_routing_results.csv, routing_error_test_results.csv, routing_performance_results.csv, test_route.geojson | 7 |
| OpenAQ metadata/API | openaq_endpoint_test_*, openaq_provenance_raw.json, openaq_sensor_provenance.csv, openaq_station_provenance.csv, delhi_openaq_stations.csv, delhi_filtered_stations.csv, outside_delhi_stations.csv, station_17_sensor_freshness.csv | 8 |
| Provider integration | a7_8_api_page_audit.csv, a7_8_integration_summary.json, a7_8_integration_test_results.csv, openmeteo_air_quality_response.json | 8 |
| Pollutant quality | active_pm_sensor_validation.csv, delhi_pollutant_station_coverage.csv, pollutant_anomalies.csv, validated_pollutant_measurements.csv, co_zero_history*, temporal_anomaly_* | 8 |
| PM coverage and recovery | pm_24hour_*, pm_consistency_*, pm_gap_*, pm_temporal_coverage_*, recovered_pm_*, unresolved_pm_recovery.csv, najafgarh_pm_* | 8 |
| Ozone/time | o3_8hour_*, o3_historical_measurements.csv, o3_rolling_*, o3_timestamp_* | 8 |
| AQI methodology | indian_aqi_methodology.json, indian_aqi_subindex_*, aqi_boundary_*, aqi_16hour_coverage_check.csv, aqi_readiness_*, aqi_station_eligibility.csv, aqi_sensor_eligibility.csv, aqi_severe_*, combined_aqi_*, recalculated_aqi_* | 8 |
| Data ingestion | api_refresh_*, incremental_ingestion_*, ingestion_failure_*, ingestion_schedule_*, persistent_ingestion_*, delayed_recovery_* | 8/14 |
| Spatial uncertainty | d1_category_coverage.csv, d1_facility_station_distances.csv, d1_spatial_coverage_summary.json, d2_reliability_*, d3_measurement_agreement_summary.json, d4_distance_*, d5_recommendation_uncertainty_*, d6_ranking_stability_summary.json, d7_recommendation_robustness_summary.json | 5/6/8 |
| Community and evidence | e1_gps_verification_*, e2_review_security_*, e3_photo_verification_*, e4_coordinated_review_*, e5_community_trust_*, e5_synthetic_reviews.csv, f4_evidence_*, f4_synthetic_evidence.csv | 9–11 |
| Forecasting | f3_sensor_*, f3_rolling_*, g1_forecasting_summary.json, g1_e2_*, g1_e3*, g2_metrics.csv, g2_predictions.csv, g2_summary.json, g3_ml_*, g4_station_*, g4_transfer_metrics.csv, g4_validated_hourly.csv | 12 |

Earlier shared chat mentioned `api.md`, `architecture.md`, `database.md`, `deployment.md`, `stage-05-geospatial.md`, `stage-06-scoring.md`, `stage-07-cpcb-api-research.txt`, `stage-07-remaining-work.txt`, `stage-07-routing-agent.md`; exact contents were not retrieved in this turn. New documents are reconstructed, not replacements verified against those originals.

## Evidence record template
Research ID | file and relevant section | checked date/source | dataset/version | method | actual result | limitations | implementation decision | tests | reviewer/status. Record missing evidence as unresolved. Separate observed outcomes from proposed thresholds and assumptions.
