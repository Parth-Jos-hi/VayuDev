from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import Row, Select, case, func, select, true
from sqlalchemy.orm import Session, aliased

from app.db.models.air_quality import (
    AirQualityMeasurement as Measurement,
    AirQualitySensor as Sensor,
    AirQualityStation as Station,
)
from app.db.models.venues import Venue
from app.db.repositories.spatial import geography_point
from app.schemas.air_quality import AirQualityPage, HistoricalMeasurementQuery, Pollutant
from app.schemas.geospatial import NearbyStationQuery


def _latest_observations(now: datetime) -> Select:
    return (
        select(
            Station.id.label("station_id"), Station.name.label("station_name"),
            Sensor.pollutant, Measurement.sensor_id, Measurement.value, Measurement.unit,
            Measurement.period_start, Measurement.period_end,
            Measurement.quality_status, Measurement.aggregation_type,
        )
        .select_from(Measurement).join(Measurement.sensor).join(Sensor.station)
        .where(Measurement.quality_status == "valid", Measurement.period_end <= now)
        .distinct(Station.id, Sensor.pollutant)
        .order_by(Station.id, Sensor.pollutant, Measurement.period_end.desc(), Measurement.id)
    )


class AirQualityReads:
    def __init__(self, session: Session):
        self.session = session

    def stations_in_bounds(
        self, south: float, north: float, west: float, east: float,
    ) -> list[Station]:
        return list(self.session.scalars(
            select(Station).where(
                ~Station.is_mobile,
                Station.latitude >= south,
                Station.latitude <= north,
                Station.longitude >= west,
                Station.longitude <= east,
            ).order_by(Station.id)
        ))

    def stations(self, page: AirQualityPage) -> list[Station]:
        return list(self.session.scalars(
            select(Station).order_by(Station.id).limit(page.limit).offset(page.offset)
        ))

    def station(self, station_id: UUID) -> Station | None:
        return self.session.get(Station, station_id)

    def sensors(
        self, station_id: UUID, pollutant: Pollutant | None, page: AirQualityPage
    ) -> list[Sensor]:
        query = select(Sensor).where(Sensor.station_id == station_id)
        if pollutant:
            query = query.where(Sensor.pollutant == pollutant)
        return list(self.session.scalars(
            query.order_by(Sensor.id).limit(page.limit).offset(page.offset)
        ))

    def latest(self, station_id: UUID, pollutant: Pollutant | None) -> list[Row]:
        pollutants = [pollutant] if pollutant is not None else None
        return self.latest_for_stations({station_id}, pollutants, datetime.now(timezone.utc))

    def nearby(self, filters: NearbyStationQuery) -> list[Row]:
        point = geography_point(latitude=filters.latitude, longitude=filters.longitude)
        distance = func.ST_Distance(Station.location, point).label("distance_m")
        query = select(Station, distance).where(
            ~Station.is_mobile,
            func.ST_DWithin(Station.location, point, filters.radius_m),
        )
        if filters.pollutant is not None:
            query = query.where(Station.sensors.any(Sensor.pollutant == filters.pollutant))
        return list(self.session.execute(
            query.order_by(distance, Station.id).limit(filters.limit).offset(filters.offset)
        ))

    def sensors_for_stations(
        self, station_ids: set[UUID], pollutants: list[Pollutant] | None,
    ) -> list[Sensor]:
        if not station_ids:
            return []
        query = select(Sensor).where(Sensor.station_id.in_(station_ids))
        if pollutants is not None:
            query = query.where(Sensor.pollutant.in_(pollutants))
        return list(self.session.scalars(
            query.order_by(Sensor.station_id, Sensor.pollutant, Sensor.id)
        ))

    def latest_for_stations(
        self, station_ids: set[UUID], pollutants: list[Pollutant] | None, now: datetime,
    ) -> list[Row]:
        if not station_ids:
            return []
        query = _latest_observations(now).where(Station.id.in_(station_ids))
        if pollutants is not None:
            query = query.where(Sensor.pollutant.in_(pollutants))
        return list(self.session.execute(query))

    def venue_station_candidates(
        self, venue_ids: list[UUID], radius_m: int, station_limit: int,
        pollutants: list[Pollutant], now: datetime, fresh_since: datetime,
    ) -> list[Row]:
        # Keep the nearest fixed stations plus one station with evidence per
        # pollutant. Search the full radius before applying either limit.
        candidates = select(
            Venue.id.label("venue_id"),
            Station.id.label("station_id"),
            func.ST_Distance(Venue.location, Station.location).label("distance_m"),
        ).select_from(Venue).join(
            Station, func.ST_DWithin(Station.location, Venue.location, radius_m),
        ).where(Venue.id.in_(venue_ids), ~Station.is_mobile).cte("station_candidates")

        latest = _latest_observations(now).where(
            Station.id.in_(select(candidates.c.station_id)),
            Sensor.pollutant.in_(pollutants),
        ).cte("latest_candidate_observations")

        distance_order = (candidates.c.distance_m, candidates.c.station_id)
        nearest = select(
            candidates,
            func.row_number().over(
                partition_by=candidates.c.venue_id, order_by=distance_order,
            ).label("rank"),
        ).subquery()
        by_pollutant = select(
            candidates,
            func.row_number().over(
                partition_by=(candidates.c.venue_id, latest.c.pollutant),
                order_by=((latest.c.period_end >= fresh_since).desc(), *distance_order),
            ).label("rank"),
        ).join(latest, latest.c.station_id == candidates.c.station_id).subquery()

        shortlist = select(
            nearest.c.venue_id, nearest.c.station_id, nearest.c.distance_m,
        ).where(nearest.c.rank <= station_limit).union(
            select(by_pollutant.c.venue_id, by_pollutant.c.station_id, by_pollutant.c.distance_m)
            .where(by_pollutant.c.rank == 1)
        ).subquery()

        return list(self.session.execute(
            select(shortlist.c.venue_id, Station, shortlist.c.distance_m, latest)
            .select_from(shortlist)
            .join(Station, Station.id == shortlist.c.station_id)
            .outerjoin(latest, latest.c.station_id == shortlist.c.station_id)
            .order_by(shortlist.c.venue_id, shortlist.c.distance_m, Station.id, latest.c.pollutant)
        ))

    def measurements(
        self, station_id: UUID, filters: HistoricalMeasurementQuery
    ) -> list[Measurement]:
        query = select(Measurement).join(Measurement.sensor).where(
            Sensor.station_id == station_id,
            Measurement.period_start >= filters.from_at,
            Measurement.period_start < filters.to_at,
            Measurement.quality_status != "rejected",
        )
        if filters.pollutant:
            query = query.where(Sensor.pollutant == filters.pollutant)
        if filters.aggregation_type:
            query = query.where(Measurement.aggregation_type == filters.aggregation_type)
        return list(self.session.scalars(
            query.order_by(Measurement.period_start, Measurement.id)
            .limit(filters.limit).offset(filters.offset)
        ))

    def scoring_history(
        self, station_ids: set[UUID], start: datetime, end: datetime,
    ) -> list[Row]:
        if not station_ids:
            return []
        query = select(
            Sensor.station_id, Sensor.pollutant, Measurement.sensor_id,
            Measurement.value, Measurement.unit, Measurement.period_start,
            Measurement.period_end, Measurement.aggregation_type, Measurement.quality_status,
        ).select_from(Sensor).join(Sensor.measurements).where(
            Sensor.station_id.in_(station_ids),
            Measurement.aggregation_type.in_(("hourly", "raw")),
            Measurement.period_end > start,
            Measurement.period_end <= end,
            Measurement.period_end > Measurement.period_start,
            Measurement.period_start >= start - timedelta(hours=1),
            Measurement.period_start < end,
        )
        return list(self.session.execute(query))

    def last_scoring_observations_before(
        self, station_ids: set[UUID], before: datetime,
    ) -> list[Row]:
        if not station_ids:
            return []
        hour = timedelta(hours=1)
        expected_unit = case((Sensor.pollutant == "co", "mg/m3"), else_="ug/m3")
        normalized_unit = func.translate(func.lower(Measurement.unit), "μµ³^ ", "uu3")
        eligible = (
            Measurement.sensor_id == Sensor.id,
            Measurement.quality_status == "valid",
            Measurement.aggregation_type.in_(("hourly", "raw")),
            Measurement.period_start < before,
            Measurement.period_end <= before,
            Measurement.period_end > Measurement.period_start,
            Measurement.period_end <= Measurement.period_start + hour,
            Measurement.value >= 0,
            Measurement.value < float("inf"),
            normalized_unit == expected_unit,
        )
        latest_start = select(Measurement.period_start).where(*eligible).order_by(
            Measurement.period_start.desc(),
        ).limit(1).correlate(Sensor).scalar_subquery()
        # A raw observation can start later than an hourly reading yet end
        # earlier. The one-hour cap bounds the search for the latest end.
        previous = select(Measurement.period_end).where(
            *eligible, Measurement.period_start >= latest_start - hour,
        ).order_by(Measurement.period_end.desc(), Measurement.id).limit(1)
        previous = previous.correlate(Sensor).lateral()
        query = select(
            Sensor.station_id, Sensor.pollutant, Sensor.id.label("sensor_id"),
            previous.c.period_end,
        ).select_from(Sensor).join(previous, true()).where(
            Sensor.station_id.in_(station_ids),
        )
        return list(self.session.execute(query))

    def scoring_station_matches(self, venue_ids: list[UUID], radius_m: int) -> list[Row]:
        if not venue_ids:
            return []
        distance = func.ST_Distance(Venue.location, Station.location).label("distance_m")
        query = select(Venue.id.label("venue_id"), Station.id, Station.source, distance).select_from(Venue).join(
            Station, func.ST_DWithin(Station.location, Venue.location, radius_m),
        ).where(Venue.id.in_(venue_ids), ~Station.is_mobile)
        return list(self.session.execute(query.order_by(Venue.id, distance, Station.id)))

    def colocated_station_pairs(self, station_ids: set[UUID], tolerance_m: float) -> list[tuple[UUID, UUID]]:
        if len(station_ids) < 2:
            return []
        other = aliased(Station)
        query = select(Station.id, other.id).select_from(Station).join(
            other, (Station.id < other.id)
            & func.ST_DWithin(Station.location, other.location, tolerance_m),
        ).where(Station.id.in_(station_ids), other.id.in_(station_ids))
        return [(left, right) for left, right in self.session.execute(query)]

    def coverage(self, page: AirQualityPage, now: datetime):
        stations = (
            select(Station.id).order_by(Station.id).limit(page.limit).offset(page.offset)
        ).subquery()
        return self.session.execute(
            select(
                stations.c.id,
                func.min(Measurement.period_start),
                func.max(Measurement.period_end).filter(
                    Measurement.quality_status == "valid", Measurement.period_end <= now
                ),
                func.count(Measurement.id),
            )
            .outerjoin(Sensor, Sensor.station_id == stations.c.id)
            .outerjoin(Sensor.measurements.and_(Measurement.quality_status != "rejected"))
            .group_by(stations.c.id).order_by(stations.c.id)
        ).all()
