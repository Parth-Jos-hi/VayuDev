from geoalchemy2 import Geography
from sqlalchemy import cast, func
from sqlalchemy.sql.elements import ColumnElement


def geography_point(*, latitude: float, longitude: float) -> ColumnElement:
    """Build a bound WGS84 geography point in PostGIS x/y order."""
    return cast(
        func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326),
        Geography(geometry_type="POINT", srid=4326),
    )
