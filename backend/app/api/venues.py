from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security.auth import get_current_user
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.db.session import get_db
from app.schemas.geospatial import NearbyVenue, NearbyVenueQuery, VenueAirQualityContext, VenueAirQualityQuery
from app.schemas.scoring import VenueScoreQuery, VenueScoreResponse
from app.schemas.venues import VenueCatalogQuery, VenueCatalogResponse, VenueDetail
from app.services.recommendation_service import venue_suitability
from app.services.venue_service import catalog_venues, nearby_venues, venue_air_quality, venue_detail


router = APIRouter(prefix="/venues", tags=["Venues"])
Database = Annotated[Session, Depends(get_db)]


@router.get("/nearby", response_model=list[NearbyVenue], dependencies=[Depends(get_current_user)])
def list_nearby_venues(filters: Annotated[NearbyVenueQuery, Query()], db: Database):
    """Discover venues ordered by distance, with optional outdoor air quality context."""
    return nearby_venues(VenueReads(db), AirQualityReads(db), filters)


@router.get("", response_model=VenueCatalogResponse)
def list_venues(filters: Annotated[VenueCatalogQuery, Query()], db: Database):
    """Return a bounded, filterable venue catalog."""
    return catalog_venues(VenueReads(db), filters)


@router.get("/{venue_id}", response_model=VenueDetail)
def get_venue(venue_id: UUID, db: Database):
    """Return public venue attributes without internal verification notes."""
    try:
        return venue_detail(VenueReads(db), venue_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get(
    "/{venue_id}/air-quality",
    response_model=VenueAirQualityContext,
    dependencies=[Depends(get_current_user)],
)
def get_venue_air_quality(
    venue_id: UUID, filters: Annotated[VenueAirQualityQuery, Query()], db: Database,
):
    """Find outdoor observations from fixed monitoring stations near a venue."""
    try:
        return venue_air_quality(VenueReads(db), AirQualityReads(db), venue_id, filters)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get(
    "/{venue_id}/score",
    response_model=VenueScoreResponse,
    dependencies=[Depends(get_current_user)],
)
def get_venue_score(
    venue_id: UUID, filters: Annotated[VenueScoreQuery, Query()], db: Database,
):
    """Explain venue eligibility, outdoor evidence and suitability from the supplied origin."""
    try:
        return venue_suitability(VenueReads(db), AirQualityReads(db), venue_id, filters)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
