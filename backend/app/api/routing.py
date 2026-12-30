from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.exceptions import ExternalServiceError, InvalidProviderResponse
from app.core.security.auth import get_current_user
from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.session import get_db
from app.schemas.routing import RouteQuery, RouteResponse
from app.services.routing.routing_service import compare_routes


router = APIRouter(
    prefix="/routing",
    tags=["Routing"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/compare", response_model=RouteResponse)
def compare_candidate_routes(
    filters: RouteQuery,
    db: Annotated[Session, Depends(get_db)],
) -> RouteResponse:
    try:
        return compare_routes(AirQualityReads(db), filters)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except InvalidProviderResponse as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except ExternalServiceError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
