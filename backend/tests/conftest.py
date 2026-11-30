from collections.abc import Generator
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.models.air_quality import (
    AirQualityStation, AirQualitySensor, AirQualityMeasurement, AirQualityIngestionRun,
)
from app.db.models.venues import Venue
from app.db.session import engine


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:

    connection = engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield db

    finally:
        try:
            db.close()

        finally:
            try:
                if transaction.is_active:
                    transaction.rollback()

            finally:
                connection.close()


@pytest.fixture
def air_quality_db_session(db_session: Session) -> Session:
    """Give dataset-wide queries empty tables for the lifetime of this test."""
    schema = f"test_air_quality_{uuid4().hex}"
    with db_session.begin():
        connection = db_session.connection()
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
        connection.execute(
            text("SELECT set_config('search_path', :prefix || current_setting('search_path'), true)"),
            {"prefix": schema + ","},
        )
        for model in (AirQualityStation, AirQualitySensor, AirQualityMeasurement, AirQualityIngestionRun):
            model.__table__.create(connection)
    return db_session


@pytest.fixture
def geospatial_db_session(air_quality_db_session: Session) -> Session:
    with air_quality_db_session.begin():
        Venue.__table__.create(air_quality_db_session.connection())
    return air_quality_db_session
