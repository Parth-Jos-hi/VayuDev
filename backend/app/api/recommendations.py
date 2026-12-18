from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security.auth import get_current_user
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.db.session import get_db
from app.schemas.scoring import RecommendationQuery, RecommendationResponse
from app.services.recommendation_service import recommend_venues


router = APIRouter(prefix="/recommendations", tags=["Recommendations"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=RecommendationResponse)
def list_recommendations(
    filters: Annotated[RecommendationQuery, Query()], db: Annotated[Session, Depends(get_db)],
):
    """Rank verified venues and show provisional candidates near the supplied coordinates."""
    return recommend_venues(VenueReads(db), AirQualityReads(db), filters)
