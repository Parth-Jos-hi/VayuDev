from uuid import UUID

from geoalchemy2 import Geometry
from sqlalchemy import Row, cast, func, select
from sqlalchemy.orm import Session

from app.db.models.venues import Venue
from app.db.repositories.spatial import geography_point
from app.schemas.geospatial import NearbyVenueQuery


class VenueReads:
    def __init__(self, session: Session):
        self.session = session

    def nearby(self, filters: NearbyVenueQuery) -> list[Row]:
        point = geography_point(latitude=filters.latitude, longitude=filters.longitude)
        geometry = cast(Venue.location, Geometry(srid=4326))
        distance = func.ST_Distance(Venue.location, point).label("distance_m")
        query = select(
            Venue.id, Venue.name, Venue.category, Venue.access_type,
            Venue.verification_status, Venue.public_access_verified,
            func.ST_Y(geometry).label("latitude"), func.ST_X(geometry).label("longitude"),
            distance,
        ).where(
            func.ST_DWithin(Venue.location, point, filters.radius_m),
            ~func.ST_IsEmpty(geometry),
        )
        if filters.category is not None:
            query = query.where(Venue.category == filters.category)
        if filters.access_type is not None:
            query = query.where(Venue.access_type == filters.access_type)
        if filters.verification_status is not None:
            query = query.where(Venue.verification_status == filters.verification_status)
        return list(self.session.execute(
            query.order_by(distance, Venue.id).limit(filters.limit).offset(filters.offset)
        ))

    def coordinates(self, venue_id: UUID) -> Row | None:
        geometry = cast(Venue.location, Geometry(srid=4326))
        return self.session.execute(
            select(
                func.ST_Y(geometry).label("latitude"), func.ST_X(geometry).label("longitude"),
            ).where(Venue.id == venue_id)
        ).one_or_none()
