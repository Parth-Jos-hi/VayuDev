from uuid import UUID

from geoalchemy2 import Geometry
from sqlalchemy import Row, Select, cast, func, select
from sqlalchemy.orm import Session

from app.db.models.venues import Venue
from app.db.repositories.spatial import geography_point
from app.schemas.geospatial import NearbyVenueQuery
from app.schemas.scoring import RecommendationQuery, VenueScoreQuery
from app.schemas.venues import VenueCatalogQuery


def _venue_projection(latitude: float, longitude: float) -> Select:
    point = geography_point(latitude=latitude, longitude=longitude)
    geometry = cast(Venue.location, Geometry(srid=4326))
    return select(
        Venue.id, Venue.name, Venue.category, Venue.access_type,
        Venue.verification_status, Venue.public_access_verified,
        func.ST_Y(geometry).label("latitude"), func.ST_X(geometry).label("longitude"),
        func.ST_Distance(Venue.location, point).label("distance_m"),
    )


def _nearby_venues(filters: NearbyVenueQuery | RecommendationQuery) -> Select:
    point = geography_point(latitude=filters.latitude, longitude=filters.longitude)
    geometry = cast(Venue.location, Geometry(srid=4326))
    query = _venue_projection(filters.latitude, filters.longitude).where(
        func.ST_DWithin(Venue.location, point, filters.radius_m),
        ~func.ST_IsEmpty(geometry),
    )
    if filters.category is not None:
        query = query.where(Venue.category == filters.category)
    return query


def _catalog_filters(query: Select, filters: VenueCatalogQuery) -> Select:
    if filters.q:
        escaped = filters.q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.where(Venue.name.ilike(f"%{escaped}%", escape="\\"))
    if filters.category is not None:
        query = query.where(Venue.category == filters.category)
    if filters.access_type is not None:
        query = query.where(Venue.access_type == filters.access_type)
    if filters.verification_status is not None:
        query = query.where(Venue.verification_status == filters.verification_status)
    return query


def _catalog_projection() -> Select:
    geometry = cast(Venue.location, Geometry(srid=4326))
    return select(
        Venue.id, Venue.name, Venue.category, Venue.address,
        func.ST_Y(geometry).label("latitude"),
        func.ST_X(geometry).label("longitude"),
        Venue.access_type, Venue.verification_status, Venue.public_access_verified,
    )


def _detail_projection() -> Select:
    return _catalog_projection().add_columns(
        Venue.opening_hours, Venue.fee, Venue.website, Venue.wheelchair,
        Venue.indoor_space_verified, Venue.air_conditioning_verified,
        Venue.emergency_access_verified, Venue.source,
        Venue.last_synced_at, Venue.last_verified,
    )


class VenueReads:
    def __init__(self, session: Session):
        self.session = session

    def nearby(self, filters: NearbyVenueQuery) -> list[Row]:
        query = _nearby_venues(filters)
        if filters.access_type is not None:
            query = query.where(Venue.access_type == filters.access_type)
        if filters.verification_status is not None:
            query = query.where(Venue.verification_status == filters.verification_status)
        return list(self.session.execute(
            query.order_by("distance_m", Venue.id).limit(filters.limit).offset(filters.offset)
        ))

    def catalog(self, filters: VenueCatalogQuery) -> tuple[list[Row], int]:
        query = _catalog_filters(_catalog_projection(), filters)
        count_query = _catalog_filters(select(func.count()).select_from(Venue), filters)
        total = self.session.execute(count_query).scalar_one()
        rows = self.session.execute(
            query.order_by(Venue.name.asc().nullslast(), Venue.id)
            .limit(filters.limit)
            .offset(filters.offset)
        ).all()
        return list(rows), total

    def detail(self, venue_id: UUID) -> Row | None:
        return self.session.execute(
            _detail_projection().where(Venue.id == venue_id)
        ).one_or_none()

    def recommendation_candidates(self, filters: RecommendationQuery) -> list[Row]:
        query = _nearby_venues(filters).add_columns(Venue.wheelchair)
        return list(self.session.execute(query))

    def scoring_venue(self, venue_id: UUID, filters: VenueScoreQuery) -> Row | None:
        query = _venue_projection(filters.latitude, filters.longitude).add_columns(Venue.wheelchair)
        return self.session.execute(query.where(Venue.id == venue_id)).one_or_none()

    def coordinates(self, venue_id: UUID) -> Row | None:
        geometry = cast(Venue.location, Geometry(srid=4326))
        return self.session.execute(
            select(
                func.ST_Y(geometry).label("latitude"), func.ST_X(geometry).label("longitude"),
            ).where(Venue.id == venue_id)
        ).one_or_none()
