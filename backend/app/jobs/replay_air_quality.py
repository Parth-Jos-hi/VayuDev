"""Replay archived Delhi PM intervals in a rollback-only schema on the test database."""
import argparse
import csv
import json
import re
from collections import Counter
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.agents.tool_registry import build_tool_registry
from app.clients.openaq import OpenAQClient
from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.db.models import AirQualityStation, AirQualitySensor, AirQualityMeasurement
from app.db.repositories.air_quality import AirQualityRepository
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.db.session import engine
from app.ingestion.air_quality.normalizer import MeasurementNormalizer, MeasurementNormalizationError
from app.ingestion.air_quality.validator import AirQualityMeasurementValidator
from app.schemas.air_quality import StationIngestion, SensorIngestion, MeasurementIngestion
from app.schemas.routing import RouteQuery
from app.schemas.scoring import RecommendationQuery
from app.services.air_quality_reads import scoring_station_averages
from app.services.scoring.aggregation import analytical_horizon
from app.services.routing.routing_service import compare_routes
from app.services.recommendation_service import recommend_venues
from app.services.routing.geometry import sample_line, line_distance_m
from app.services.routing.exposure import calculate_route_exposure
from app.services.routing.ranking import rank_routes

ARCHIVE = Path(__file__).resolve().parents[3] / "research"
AS_OF = datetime(2026, 11, 14, tzinfo=timezone.utc)


def rows(name: str) -> Iterator[dict[str, str]]:
    with (ARCHIVE / name).open(encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source)


def load(session: Session) -> dict:
    locations = {r["location_id"]: r for r in rows("delhi_filtered_stations.csv")}
    stations, sensors, measurements = {}, {}, []
    rejected = Counter()
    validator = AirQualityMeasurementValidator()
    for r in rows("pm_consistency_measurements.csv"):
        end = datetime.fromisoformat(r["period_end_utc"])
        if not AS_OF - timedelta(days=1) < end <= AS_OF:
            continue
        if r["validation_status"] != "valid" or r["flags"]:
            rejected["archive_quality"] += 1
            continue
        sid, lid = r["sensor_id"], r["location_id"]
        loc = locations[lid]
        if loc["is_monitor"] != "True" or loc["is_mobile"] != "False":
            rejected["station_type"] += 1
            continue
        measurement = MeasurementIngestion(sensor_external_id=sid, value=r["value"],
            original_value=r["value"], original_unit=r["unit"], unit=r["unit"],
            period_start=r["timestamp_utc"], period_end=end, aggregation_type="raw")
        result = validator.validate(measurement, {sid: r["pollutant"]}, now=AS_OF)
        if not result.accepted:
            rejected.update(result.reasons)
            continue
        stations[lid] = StationIngestion(source="openaq", external_id=lid, name=r["station"],
            latitude=loc["latitude"], longitude=loc["longitude"])
        sensors[sid] = SensorIngestion(source="openaq", external_id=sid, station_external_id=lid,
            pollutant=r["pollutant"], original_unit=r["unit"])
        measurements.append(result.measurement)
    repo = AirQualityRepository(session)
    repo.upsert_stations(stations.values(), AS_OF)
    repo.upsert_sensors(sensors.values(), AS_OF)
    count = repo.upsert_measurements(measurements, "openaq", AS_OF).records_upserted
    repeated = repo.upsert_measurements(measurements, "openaq", AS_OF).records_upserted
    if repeated:
        raise ValueError("Repeated archive load changed stored observations")
    return dict(repeat_upserts=repeated, stations=len(stations), sensors=len(sensors), accepted=len(measurements),
                upserted=count, excluded=dict(rejected), latest=max(m.period_end for m in measurements))


def compare(reads: AirQualityReads) -> list[dict]:
    html = (ARCHIVE / "vayudev_alternative_routes.html").read_text(encoding="utf-8")
    lines = re.findall(r"L\.polyline\(\s*(\[\[.*?\]\])", html)
    summaries = re.findall(r"Route (\d+): ([\d.]+) km, ([\d.]+) minutes", html)
    if not lines:
        raise ValueError("Saved map contains no route geometries")
    routes = []
    for coords, (route, km, minutes) in zip(lines, summaries, strict=True):
        geometry = [[lon, lat] for lat, lon in json.loads(coords)]
        samples = sample_line(geometry, settings.routing_sample_interval_m, settings.routing_max_samples_per_route)
        duration = float(minutes) * 60
        exposure = calculate_route_exposure(reads, samples, line_distance_m(geometry), duration, AS_OF, settings)
        routes.append(dict(route_id=route, distance_m=1000 * float(km), duration_seconds=duration,
                           samples=len(samples), exposure={k:v for k,v in exposure.items() if k not in ("segments","limitations")}))
    return rank_routes(routes, settings)


def live_check(session: Session, location_id: int, sensor_id: int) -> dict:
    """Check one known PM2.5 sensor with a shared, bounded request budget."""
    as_of = datetime.now(timezone.utc)
    config = settings.model_copy(update={"openaq_max_request_budget": 5, "openaq_max_retries": 0})
    client = OpenAQClient(config=config)
    try:
        location = client.fetch_location(location_id)
        if location.get("isMonitor") is not True or location.get("isMobile") is not False:
            raise ValueError("Live qualification requires a fixed monitor")
        if not any(sensor["id"] == sensor_id and sensor["parameter"]["name"] == "pm25"
                   for sensor in client.fetch_sensors(location_id)):
            raise ValueError("The selected location does not advertise that PM2.5 sensor")
        hourly = client.fetch_hourly_measurements(sensor_id, as_of - timedelta(days=1), as_of)
    finally:
        client.close()

    normalizer = MeasurementNormalizer()
    validator = AirQualityMeasurementValidator()
    measurements = []
    rejected = Counter()
    external_id = str(sensor_id)
    for row in hourly:
        try:
            measurement = normalizer.normalize(row, external_id, aggregation_type="hourly", expected_pollutant="pm25")
        except MeasurementNormalizationError as error:
            rejected[str(error)] += 1
            continue
        result = validator.validate(measurement, {external_id: "pm25"}, now=as_of)
        if result.accepted:
            measurements.append(result.measurement)
        else:
            rejected.update(result.reasons)
    station = StationIngestion(source="openaq", external_id=str(location_id),
                               name=location["name"], **location["coordinates"])
    repo = AirQualityRepository(session)
    repo.upsert_stations([station], as_of)
    repo.upsert_sensors([SensorIngestion(source="openaq", external_id=external_id,
        station_external_id=station.external_id, pollutant="pm25", original_unit="?g/m?")], as_of)
    writes = repo.upsert_measurements(measurements, "openaq", as_of)
    reads = AirQualityReads(session)
    station_id = session.scalar(select(AirQualityStation.id))
    pm25 = scoring_station_averages(reads, {station_id}, analytical_horizon(as_of), as_of)[station_id]["pm25"].average
    response = recommend_venues(VenueReads(session), reads, RecommendationQuery(
        latitude=28.6396027, longitude=77.209199, as_of=as_of))
    report = {
        "as_of": as_of, "location_id": location_id, "sensor_id": sensor_id,
        "openaq_requests": client.http.requests_used,
        "accepted": len(measurements), "stored": writes.records_upserted, "rejected": dict(rejected),
        "pm25": pm25.model_dump(mode="json"), "recommendation_status": response.status,
        "eligible_venues": response.eligible_count,
        "scored_venues": response.eligible_count - response.unscored_count,
    }
    if pm25.status.value == "available":
        try:
            routes = compare_routes(reads, RouteQuery(
                origin={"latitude": 28.6396027, "longitude": 77.209199},
                destination={"latitude": 28.6467122, "longitude": 77.212921},
                as_of=as_of))
        except ExternalServiceError as error:
            report["routing_status"] = type(error).__name__
        else:
            report["live_routes"] = routes.model_dump(mode="json")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-sensor", nargs=2, type=int, metavar=("LOCATION_ID", "SENSOR_ID"))
    options = parser.parse_args()
    with engine.connect() as connection, Session(bind=connection) as session:
        # All writes target fresh relations. Closing the connection rolls back the schema and rows.
        connection.begin()
        schema = "aq_replay_" + uuid4().hex
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
        connection.execute(text("SELECT set_config('search_path', :prefix || current_setting('search_path'), true)"),
                           {"prefix": schema + ","})
        for model in (AirQualityStation, AirQualitySensor, AirQualityMeasurement):
            model.__table__.create(connection)
        session.begin()
        if options.live_sensor:
            print(json.dumps(live_check(session, *options.live_sensor), default=str, indent=2))
            return
        counts = load(session)
        connection.exec_driver_sql("ANALYZE air_quality_stations")
        plan = session.execute(text("""
            EXPLAIN (ANALYZE, FORMAT JSON) SELECT id FROM air_quality_stations
            WHERE NOT is_mobile AND ST_DWithin(location,
                ST_SetSRID(ST_MakePoint(77.209199,28.6396027),4326)::geography,5000)
        """)).scalar_one()[0]
        counts["spatial_query"] = plan
        reads = AirQualityReads(session)
        recommendations = {}
        for label, instant in (("archive", AS_OF), ("current", datetime.now(timezone.utc))):
            response = recommend_venues(VenueReads(session), reads, RecommendationQuery(
                latitude=28.6396027, longitude=77.209199, as_of=instant))
            recommendations[label] = dict(status=response.status, eligible=response.eligible_count,
                excluded=response.excluded_count, unscored=response.unscored_count,
                scored=response.eligible_count-response.unscored_count,
                returned_confidence=dict(Counter(item.environment.confidence.level.value for item in
                    response.recommendations + response.provisional_candidates)))
        tool = build_tool_registry(session)["get_station_aqi"]
        station_id = session.scalar(select(AirQualityStation.id).order_by(AirQualityStation.external_id))
        aqi = tool.executor(tool.argument_model(station_id=station_id, as_of=AS_OF))
        print(json.dumps(dict(agent_station_aqi=aqi.aqi.status, as_of=AS_OF, source="OpenAQ archived intervals", database=counts,
            recommendations=recommendations, routes=compare(reads)), default=str, indent=2))


if __name__ == "__main__":
    main()
