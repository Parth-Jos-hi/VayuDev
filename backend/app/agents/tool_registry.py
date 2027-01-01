from typing import Any, Callable
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.repositories.air_quality_reads import AirQualityReads
from app.db.repositories.venues import VenueReads
from app.schemas.geospatial import NearbyVenueQuery
from app.schemas.routing import RouteQuery
from app.schemas.scoring import (
    AQIQuery, RecommendationQuery, VenueScoreQuery,
)
from app.services.air_quality_reads import nearby_stations, require_station, station_aqi
from app.services.recommendation_service import recommend_venues, venue_suitability
from app.services.routing.routing_service import compare_routes
from app.services.venue_service import nearby_venues


class EmptyArguments(BaseModel):
    pass


class DiscoverVenuesArguments(NearbyVenueQuery):
    pass


class StationAQIArguments(AQIQuery):
    station_id: UUID


class VenueScoreArguments(VenueScoreQuery):
    venue_id: UUID


class RecommendArguments(RecommendationQuery):
    pass


class CompareRoutesArguments(RouteQuery):
    pass


class RegisteredTool:
    def __init__(
        self,
        name: str,
        description: str,
        argument_model: type[BaseModel],
        executor: Callable[[BaseModel], Any],
    ) -> None:
        self.name = name
        self.description = description
        self.argument_model = argument_model
        self.executor = executor


def build_tool_registry(db: Session) -> dict[str, RegisteredTool]:
    air_quality = AirQualityReads(db)
    venues = VenueReads(db)

    def discover(arguments: BaseModel) -> list:
        assert isinstance(arguments, DiscoverVenuesArguments)
        return nearby_venues(venues, air_quality, arguments)

    def get_station_aqi(arguments: BaseModel) -> dict:
        assert isinstance(arguments, StationAQIArguments)
        station = require_station(air_quality, arguments.station_id)
        return station_aqi(air_quality, station, arguments.as_of)

    def venue_score(arguments: BaseModel) -> dict:
        assert isinstance(arguments, VenueScoreArguments)
        return venue_suitability(
            venues, air_quality, arguments.venue_id,
            VenueScoreQuery(
                latitude=arguments.latitude,
                longitude=arguments.longitude,
                as_of=arguments.as_of,
                station_radius_m=arguments.station_radius_m,
            ),
        )

    def recommend(arguments: BaseModel) -> dict:
        assert isinstance(arguments, RecommendArguments)
        return recommend_venues(venues, air_quality, arguments)

    def routes(arguments: BaseModel) -> dict:
        assert isinstance(arguments, CompareRoutesArguments)
        return compare_routes(air_quality, arguments)

    return {
        "discover_venues": RegisteredTool(
            "discover_venues",
            "Discover nearby venues using coordinates and optional filters.",
            DiscoverVenuesArguments,
            discover,
        ),
        "get_station_aqi": RegisteredTool(
            "get_station_aqi",
            "Get the calculated AQI and averages for one monitoring station.",
            StationAQIArguments,
            get_station_aqi,
        ),
        "get_venue_score": RegisteredTool(
            "get_venue_score",
            "Get eligibility, outdoor evidence and suitability for one venue.",
            VenueScoreArguments,
            venue_score,
        ),
        "recommend_venues": RegisteredTool(
            "recommend_venues",
            "Rank eligible nearby venues using Stage 6 scoring.",
            RecommendArguments,
            recommend,
        ),
        "compare_routes": RegisteredTool(
            "compare_routes",
            "Compare pedestrian routes with PM2.5 exposure estimates.",
            CompareRoutesArguments,
            routes,
        ),
    }


def openai_tool_definitions(registry: dict[str, RegisteredTool]) -> list[dict[str, Any]]:
    definitions = []
    for tool in registry.values():
        definitions.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.argument_model.model_json_schema(),
            },
        })
    return definitions
