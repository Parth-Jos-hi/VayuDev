from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from geoalchemy2.elements import WKTElement
from sqlalchemy import event

from app.core.config import settings
from app.core.security.auth import get_current_user
from app.db.models.air_quality import AirQualityMeasurement, AirQualitySensor, AirQualityStation
from app.db.models.venues import Venue
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.db.session import get_db
from app.main import app
from app.schemas.geospatial import NearbyStationQuery, NearbyVenueQuery, VenueAirQualityQuery
from app.services.air_quality_reads import nearby_stations
from app.services.venue_service import nearby_venues, venue_air_quality


ORIGIN = {"latitude": 28.6, "longitude": 77.2}
VENUES = "/api/v1/venues"
STATIONS = "/api/v1/air-quality/stations"


def point(longitude, latitude):
    return WKTElement(f"POINT({longitude} {latitude})", srid=4326)


def add_station(db, longitude, *, mobile=False):
    station = AirQualityStation(
        source="openaq", external_id=str(uuid4()), name=f"Station {longitude}",
        latitude=28.6, longitude=longitude, location=point(longitude, 28.6),
        is_active=False, is_mobile=mobile,
    )
    db.add(station)
    db.flush()
    return station


def add_sensor(db, station, pollutant):
    sensor = AirQualitySensor(
        station_id=station.id, source="openaq", external_id=str(uuid4()), pollutant=pollutant,
        original_unit="µg/m³", is_active=False,
    )
    db.add(sensor)
    db.flush()
    return sensor


def add_observation(db, sensor, end, value, quality="valid"):
    db.add(AirQualityMeasurement(
        sensor_id=sensor.id, period_start=end - timedelta(minutes=1), period_end=end,
        aggregation_type="raw", quality_status=quality, value=value, original_value=value,
        unit=sensor.original_unit, original_unit=sensor.original_unit,
    ))


@pytest.fixture
def discovery_data(geospatial_db_session, monkeypatch):
    db = geospatial_db_session
    monkeypatch.setattr(settings, "supported_pollutants", ["pm25", "pm10"])
    monkeypatch.setattr(settings, "air_quality_freshness_seconds", 3600)
    now = datetime.now(timezone.utc)
    old = now - timedelta(seconds=settings.air_quality_freshness_seconds + 60)
    fresh = now - timedelta(seconds=min(settings.air_quality_freshness_seconds / 2, 15))
    with db.begin():
        db.add_all([
            Venue(id=UUID(int=1), name="Library", category="library", location=point(77.2, 28.6)),
            Venue(
                id=UUID(int=2), name="Clinic", category="clinic", access_type="explicitly_permitted",
                verification_status="verified", public_access_verified="yes", location=point(77.2, 28.6),
            ),
            Venue(id=UUID(int=3), name="Hospital", category="hospital", location=point(77.21, 28.6)),
            Venue(id=UUID(int=4), category="library", location=point(78, 28.6)),
            Venue(id=UUID(int=5), category="library", location=WKTElement("POINT EMPTY", srid=4326)),
            Venue(id=UUID(int=6), category="library", location=point(0.01, 0)),
        ])
        no_data = add_station(db, 77.2)
        stale = add_station(db, 77.201)
        pm25 = add_station(db, 77.202)
        pm10 = add_station(db, 77.21)
        mobile = add_station(db, 77.2001, mobile=True)

        add_observation(db, add_sensor(db, no_data, "so2"), fresh, 1, "suspect")
        add_observation(db, add_sensor(db, stale, "pm25"), old, 19)
        sensor = add_sensor(db, pm25, "pm25")
        add_observation(db, sensor, old, 21)
        add_observation(db, sensor, fresh, 22)
        add_observation(db, sensor, now, 100, "rejected")
        add_observation(db, sensor, now + timedelta(hours=1), 999)
        add_observation(db, add_sensor(db, pm10, "pm10"), fresh, 43)
        add_observation(db, add_sensor(db, mobile, "pm10"), fresh, 99)
    return db, now, [station.id for station in (no_data, stale, pm25, pm10, mobile)]


def test_venue_order_filters_pagination_and_geodesic_distance(discovery_data):
    db, _, _ = discovery_data
    repo = VenueReads(db)
    rows = repo.nearby(NearbyVenueQuery(**ORIGIN))
    assert [row.id.int for row in rows] == [1, 2, 3]
    assert rows[0].distance_m == rows[1].distance_m == 0
    assert (rows[0].latitude, rows[0].longitude) == (28.6, 77.2)
    assert repo.nearby(NearbyVenueQuery(**ORIGIN, limit=1, offset=1))[0].id.int == 2
    assert repo.nearby(NearbyVenueQuery(**ORIGIN, limit=1, offset=3)) == []
    assert [
        row.id.int for row in repo.nearby(NearbyVenueQuery(
            **ORIGIN, category="clinic", access_type="explicitly_permitted", verification_status="verified",
        ))
    ] == [2]
    for filters in ({"category": "school"}, {"access_type": "conditional"}, {"verification_status": "rejected"}):
        assert repo.nearby(NearbyVenueQuery(**ORIGIN, **filters)) == []
    assert repo.nearby(NearbyVenueQuery(latitude=0, longitude=0, radius_m=1113)) == []
    rows = repo.nearby(NearbyVenueQuery(latitude=0, longitude=0, radius_m=1114))
    assert rows[0].distance_m == pytest.approx(1113.1949, abs=0.01)


def test_nearby_station_search_filters_and_optional_observations(discovery_data):
    db, now, (no_data, stale, pm25, pm10, _) = discovery_data
    repo = AirQualityReads(db)
    assert [station.id for station, _ in repo.nearby(NearbyStationQuery(**ORIGIN))] == [
        no_data, stale, pm25, pm10,
    ]
    assert repo.nearby(NearbyStationQuery(**ORIGIN, limit=1, offset=2))[0][0].id == pm25
    rows = nearby_stations(repo, NearbyStationQuery(**ORIGIN, pollutant="pm10"), now)
    assert [row.id for row in rows] == [pm10]
    assert rows[0].observations is None
    assert rows[0].availability is None
    rows = nearby_stations(repo, NearbyStationQuery(**ORIGIN, pollutant="pm25", include_observations=True), now)
    assert [(row.id, row.availability) for row in rows] == [(stale, "stale"), (pm25, "recent")]
    assert [row.observations[0].value for row in rows] == [19, 22]
    assert not rows[1].is_active and not rows[1].sensors[0].is_active


def test_venue_station_association_coverage_states_and_query_count(discovery_data):
    db, _, (no_data, stale, pm25, pm10, _) = discovery_data
    venue_reads, air_quality = VenueReads(db), AirQualityReads(db)
    queries = []

    def count_query(conn, cursor, statement, parameters, context, executemany):
        queries.append(statement)

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", count_query)
    try:
        venues = nearby_venues(venue_reads, air_quality, NearbyVenueQuery(
            **ORIGIN, include_air_quality=True, station_limit=2,
        ))
    finally:
        event.remove(connection, "before_cursor_execute", count_query)
    assert len(venues) == 3
    assert len(queries) == 3
    context = venues[0].air_quality
    assert context.nearest_station_id == no_data
    assert context.nearest_station_distance_m == 0
    assert [station.id for station in context.stations] == [pm25, pm10]
    assert context.availability == "recent"
    assert [observation.value for station in context.stations for observation in station.observations] == [22, 43]

    def context_for(venue_id=1, **filters):
        return venue_air_quality(venue_reads, air_quality, UUID(int=venue_id), VenueAirQualityQuery(**filters))

    assert context_for(station_limit=1).availability == "insufficient_coverage"
    assert context_for(station_radius_m=120).availability == "insufficient_coverage"
    old_context = context_for(station_radius_m=120, pollutant="pm25")
    assert old_context.availability == "stale"
    assert stale in [station.id for station in old_context.stations]
    assert old_context.stations[1].observations[0].value == 19
    missing = context_for(station_radius_m=1)
    assert missing.availability == "missing_pollutant_data"
    assert missing.missing_pollutants == ["pm25", "pm10"]
    assert context_for(pollutant="so2").availability == "missing_pollutant_data"
    assert context_for(venue_id=4, station_radius_m=1).availability == "no_eligible_station"
    assert context_for(venue_id=5).availability == "location_unavailable"


def test_radius_predicates_can_use_both_gist_indexes(discovery_data):
    db, _, _ = discovery_data
    connection = db.connection()
    queries = []

    def record_query(conn, cursor, statement, parameters, context, executemany):
        queries.append((statement, parameters))

    event.listen(connection, "before_cursor_execute", record_query)
    try:
        VenueReads(db).nearby(NearbyVenueQuery(**ORIGIN, radius_m=100))
        AirQualityReads(db).nearby(NearbyStationQuery(**ORIGIN, radius_m=100))
    finally:
        event.remove(connection, "before_cursor_execute", record_query)

    # The tiny fixture can favour a sequential scan under normal planner costs.
    connection.exec_driver_sql("SET LOCAL enable_seqscan = off")
    for (query, parameters), index in zip(
        queries, ("idx_venues_location", "idx_air_quality_stations_location"), strict=True,
    ):
        plan = connection.exec_driver_sql("EXPLAIN " + query, parameters).scalars().all()
        assert any(index in line and "Scan" in line for line in plan)


def test_geospatial_api_against_postgis(discovery_data, monkeypatch):
    db, _, (_, _, _, pm10, _) = discovery_data
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: {"sub": str(uuid4())})
    with TestClient(app) as client:
        response = client.get(f"{VENUES}/nearby", params=ORIGIN | {
            "include_air_quality": True, "category": "clinic", "limit": 1,
        })
        assert response.status_code == 200
        venue, = response.json()
        assert (venue["id"], venue["public_access_verified"], venue["distance_m"]) == (str(UUID(int=2)), "yes", 0)
        context = client.get(f"{VENUES}/{venue['id']}/air-quality")
        assert context.status_code == 200
        assert context.json()["availability"] == venue["air_quality"]["availability"] == "recent"
        station = client.get(f"{STATIONS}/nearby", params=ORIGIN | {
            "pollutant": "pm10", "include_observations": True,
        })
        assert station.status_code == 200
        assert station.json()[0]["id"] == str(pm10)
        assert station.json()[0]["observations"][0]["unit"] == "µg/m³"
        assert client.get(f"{VENUES}/{uuid4()}/air-quality").status_code == 404
        assert client.get(f"{VENUES}/nearby", params={"latitude": 0, "longitude": 0, "radius_m": 1}).json() == []
        assert client.get(f"{STATIONS}/nearby", params={"latitude": 0, "longitude": 0}).json() == []
