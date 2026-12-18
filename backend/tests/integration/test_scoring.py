from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from geoalchemy2.elements import WKTElement
from sqlalchemy import event, select, text

from app.core.config import settings
from app.core.security.auth import get_current_user
from app.db.models.air_quality import AirQualityMeasurement, AirQualitySensor, AirQualityStation
from app.db.models.venues import Venue
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.db.session import get_db
from app.main import app
from app.schemas.scoring import RecommendationQuery
from app.services.recommendation_service import recommend_venues


ORIGIN = {"latitude": 28.6, "longitude": 77.2}
AS_OF = datetime(2026, 11, 25, 10, 10, tzinfo=timezone.utc)


def point(longitude):
    return WKTElement(f"POINT({longitude} 28.6)", srid=4326)


def add_station(db, longitude, *, mobile=False):
    station = AirQualityStation(
        source="openaq", external_id=str(uuid4()), latitude=28.6, longitude=longitude,
        location=point(longitude), is_active=False, is_mobile=mobile,
    )
    db.add(station)
    db.flush()
    return station.id


def add_history(db, station_id, pollutant, value, latest, count=24, *, quality="valid"):
    sensor = AirQualitySensor(
        station_id=station_id, source="openaq", external_id=str(uuid4()),
        pollutant=pollutant, original_unit="ug/m3", is_active=False,
    )
    db.add(sensor)
    db.flush()
    for hour in range(count):
        end = latest - timedelta(hours=hour)
        db.add(AirQualityMeasurement(
            sensor_id=sensor.id, value=value, unit="ug/m3", original_value=value,
            original_unit="ug/m3", period_start=end - timedelta(hours=1),
            period_end=end, aggregation_type="hourly", quality_status=quality,
        ))


@pytest.fixture
def scoring_data(geospatial_db_session, monkeypatch):
    db = geospatial_db_session
    as_of = AS_OF
    end = as_of - timedelta(minutes=10)
    monkeypatch.setattr(settings, "air_quality_freshness_seconds", 3600)
    with db.begin():
        for venue_id, longitude, access, status, public in [
            (1, 77.2, "explicitly_permitted", "verified", "yes"),
            (2, 77.213, "explicitly_permitted", "verified", "yes"),
            (3, 77.213, "explicitly_permitted", "verified", "yes"),
            (4, 77.213, "unknown", "pending", "unknown"),
            (5, 77.213, "restricted", "verified", "yes"),
            (6, 77.23, "explicitly_permitted", "verified", "yes"),
        ]:
            db.add(Venue(
                id=UUID(int=venue_id), category="library", location=point(longitude), wheelchair="limited",
                access_type=access, verification_status=status, public_access_verified=public,
            ))
        db.add(Venue(id=UUID(int=7), category="clinic", location=WKTElement("POINT EMPTY", srid=4326)))
        near = add_station(db, 77.2)
        clean = add_station(db, 77.213)
        alias = add_station(db, 77.2132)
        stale = add_station(db, 77.23)
        mobile = add_station(db, 77.213, mobile=True)
        add_history(db, near, "pm25", 225, end)
        add_history(db, clean, "pm25", 20, end)
        add_history(db, clean, "pm10", 50, end)
        add_history(db, clean, "no2", 81, end)
        add_history(db, alias, "pm25", 45, end)
        add_history(db, stale, "pm25", 133, end - timedelta(hours=28), count=1)
        add_history(db, mobile, "pm25", 1, end)
        add_history(db, clean, "so2", 10, end + timedelta(hours=1), count=1)
        add_history(db, clean, "nh3", 100, end, quality="suspect")
    return db, as_of, clean, alias


def test_recommendation_batches_evidence_and_ranks_before_limit(scoring_data):
    db, as_of, clean, alias = scoring_data
    params = ORIGIN | {"as_of": as_of, "station_radius_m": 450, "radius_m": 4000}
    statements = []

    def record(connection, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(db.bind, "before_cursor_execute", record)
    try:
        repository, air_quality = VenueReads(db), AirQualityReads(db)
        narrow_params = params | {"radius_m": 200, "limit": 1}
        narrow = recommend_venues(repository, air_quality, RecommendationQuery(**narrow_params))
        assert narrow.eligible_count == 1
        assert [item.venue_id.int for item in narrow.recommendations] == [1]
        assert len(statements) == 4  # One station needs no co-location query.
        statements.clear()
        one = recommend_venues(repository, air_quality, RecommendationQuery(**params, limit=1))
        assert len(statements) == 5
        statements.clear()
        multiple = recommend_venues(repository, air_quality, RecommendationQuery(**params, limit=6))
        assert len(statements) == 5
    finally:
        event.remove(db.bind, "before_cursor_execute", record)

    assert one.status == "available"
    assert one.eligible_count == 5 and one.excluded_count == 1 and one.unscored_count == 1
    assert [item.venue_id.int for item in one.recommendations] == [2]
    assert [item.venue_id.int for item in multiple.recommendations] == [2, 3, 1]
    assert [item.rank for item in multiple.recommendations] == [1, 2, 3]
    assert multiple.recommendations[0].score == multiple.recommendations[1].score
    assert multiple.recommendations[0].components.environment.factor == pytest.approx(1 - 33 / 500)
    assert "share this PM2.5 evidence" in multiple.recommendations[0].explanations[-1]
    estimate = one.recommendations[0].environment.estimates[0]
    assert estimate.independent_station_count == 1
    assert estimate.evidence[0].station_id == clean
    assert estimate.evidence[0].colocated_station_ids == [alias]
    assert [item.venue_id.int for item in one.provisional_candidates] == [4]
    stale = one.unscored_candidates[0]
    assert stale.venue_id.int == 6 and stale.score is None
    assert stale.environment.estimates[0].status == "stale"
    assert stale.environment.confidence.level == "insufficient"


def test_scoring_api_runs_against_postgis(scoring_data, monkeypatch):
    db, as_of, clean, _ = scoring_data
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: {"sub": str(uuid4())})
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    at = {"as_of": as_of.isoformat()}
    params = ORIGIN | at | {"station_radius_m": 450}
    with TestClient(app) as client:
        station = client.get(f"/api/v1/air-quality/stations/{clean}/aqi", params=at)
        assert station.status_code == 200
        assert station.json()["aqi"]["index"] == 101
        assert station.json()["aqi"]["dominant_pollutants"] == ["no2"]
        assert station.json()["averages"][3]["status"] == "missing"
        assert station.json()["averages"][6]["status"] == "insufficient_coverage"
        individual = client.get(f"/api/v1/venues/{UUID(int=2)}/score", params=params)
        assert individual.status_code == 200
        assert individual.json()["wheelchair"] == "limited"
        ranked = client.get("/api/v1/recommendations", params=params | {"limit": 1})
        assert ranked.status_code == 200
        assert ranked.json()["recommendations"][0]["score"] == individual.json()["score"]
        assert ranked.json()["recommendations"][0]["environment"] == individual.json()["environment"]
        restricted = client.get(f"/api/v1/venues/{UUID(int=5)}/score", params=params)
        assert restricted.json()["eligibility"]["reasons"] == ["restricted_access"]
        assert restricted.json()["score"] is None
        empty = client.get(f"/api/v1/venues/{UUID(int=7)}/score", params=params)
        assert empty.json()["eligibility"]["reasons"] == ["location_unavailable"]
        for path in (f"/api/v1/venues/{uuid4()}/score", f"/api/v1/air-quality/stations/{uuid4()}/aqi"):
            assert client.get(path, params=at if "stations" in path else params).status_code == 404
        assert client.get("/api/v1/recommendations", params=params | {"category": "clinic"}).json()["status"] == (
            "no_eligible_venues"
        )
        assert client.get(
            "/api/v1/recommendations", params=params | {"longitude": 77.23, "radius_m": 100},
        ).json()["status"] == "insufficient_evidence"


def test_historical_lookup_uses_latest_valid_end_across_overlapping_periods(geospatial_db_session):
    db = geospatial_db_session
    end = datetime(2026, 11, 25, 10, tzinfo=timezone.utc)
    with db.begin():
        station_id = add_station(db, 77.2)
        add_history(db, station_id, "pm25", 30, end, count=1)
        sensor_id = db.scalar(select(AirQualitySensor.id).where(AirQualitySensor.station_id == station_id))
        for start, finish, unit in [
            (end - timedelta(minutes=15), end - timedelta(minutes=10), "µg/m³"),
            (end, end + timedelta(minutes=15), "mg/m3"),
        ]:
            db.add(AirQualityMeasurement(
                sensor_id=sensor_id, value=30, unit=unit, original_value=30, original_unit=unit,
                period_start=start, period_end=finish, aggregation_type="raw", quality_status="valid",
            ))

    previous = AirQualityReads(db).last_scoring_observations_before({station_id}, end + timedelta(hours=1))
    assert len(previous) == 1
    assert previous[0].period_end == end


def test_batched_history_selects_only_requested_stations_and_completed_intervals(geospatial_db_session):
    db = geospatial_db_session
    start = AS_OF - timedelta(hours=24)
    hour = timedelta(hours=1)
    with db.begin():
        first = add_station(db, 77.2)
        second = add_station(db, 77.21)
        unrelated = add_station(db, 77.22)
        add_history(db, first, "pm25", 71, start, count=1)
        add_history(db, second, "pm25", 30, AS_OF, count=1)
        add_history(db, unrelated, "pm25", 77, AS_OF, count=1)
        sensor = db.scalar(select(AirQualitySensor.id).where(AirQualitySensor.station_id == first))
        for begin, end, kind, value in [
            (start - hour / 2, start + hour / 2, "raw", 20),
            (AS_OF - hour / 2, AS_OF + hour / 2, "raw", 72),
            (AS_OF - hour, AS_OF, "daily", 73),
            (AS_OF - hour / 2, AS_OF - hour / 2, "raw", 74),
        ]:
            db.add(AirQualityMeasurement(
                sensor_id=sensor, value=value, unit="ug/m3", original_value=value, original_unit="ug/m3",
                period_start=begin, period_end=end, aggregation_type=kind, quality_status="valid",
            ))

    repository = AirQualityReads(db)
    rows = repository.scoring_history({first, second}, start, AS_OF)
    assert {(row.station_id, row.value, row.period_start, row.period_end) for row in rows} == {
        (first, 20, start - hour / 2, start + hour / 2),
        (second, 30, AS_OF - hour, AS_OF),
    }
    assert len(rows) == 2
    assert repository.scoring_history(set(), start, AS_OF) == []


def test_postgis_station_matches_apply_each_venues_radius_and_exclude_mobile_monitors(geospatial_db_session):
    db = geospatial_db_session
    west, east = UUID(int=10), UUID(int=11)
    with db.begin():
        db.add_all([
            Venue(id=west, category="library", location=point(77.2)),
            Venue(id=east, category="library", location=point(77.205)),
        ])
        fixed_west = add_station(db, 77.2)
        shared = add_station(db, 77.204)
        fixed_east = add_station(db, 77.205)
        add_station(db, 77.2, mobile=True)

    rows = AirQualityReads(db).scoring_station_matches([east, west], radius_m=450)
    assert [(venue_id, station_id) for venue_id, station_id, _, _ in rows] == [
        (west, fixed_west), (west, shared), (east, fixed_east), (east, shared),
    ]
    assert rows[0].distance_m == rows[2].distance_m == 0
    assert 0 < rows[3].distance_m < rows[1].distance_m < 450


def test_scoring_schema_is_private_to_the_outer_test_transaction(geospatial_db_session):
    db = geospatial_db_session
    with db.begin():
        connection = db.connection()
        schema = db.scalar(text("SELECT current_schema()"))
        assert schema.startswith("test_air_quality_")
        table_schemas = db.execute(text("""
            SELECT n.nspname
            FROM unnest(ARRAY['venues', 'air_quality_stations', 'air_quality_sensors',
                              'air_quality_measurements']) AS tables(name)
            JOIN pg_class AS c ON c.oid = to_regclass(tables.name::text)
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
        """)).scalars().all()
        assert table_schemas == [schema] * 4
        add_station(db, 77.2)

    assert connection.in_transaction()
    with connection.engine.connect() as observer:
        assert observer.scalar(text("SELECT to_regnamespace(:name)"), {"name": schema}) is None
