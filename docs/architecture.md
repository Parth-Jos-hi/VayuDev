# VayuDev Backend Architecture

FastAPI routes use the shared Supabase bearer-token dependency and SQLAlchemy session. Repositories query PostgreSQL and PostGIS. Service functions connect these reads to ingestion, discovery and scoring workflows. Pydantic models define request and response contracts.

## Discovery and recommendation flow

```mermaid
flowchart LR
    A["Authenticated request"] --> B["Venue radius query and eligibility"]
    B --> C["PostGIS venue-to-station matches"]
    C --> D["Batch historical measurements"]
    D --> E["Station pollutant averages and sub-indices"]
    E --> F["Venue estimates and confidence"]
    F --> G["Suitability and explanations"]
    G --> H["Verified, provisional and unscored results"]
```

- `app/db/repositories/venues.py` shares the Stage 5 spatial filtering with recommendations. Discovery applies distance pagination. Recommendations evaluate the whole eligible radius before limiting the ranked response.
- `app/db/repositories/air_quality_reads.py` fetches fixed station matches, co-location pairs and bounded measurement windows. `app/services/air_quality_reads.py` computes the pollutant averages once for each station in a request.
- `app/services/scoring/` holds deterministic aggregation, AQI, spatial estimation, confidence, eligibility and ranking functions. They accept explicit reference times, domain data and configuration so the API and future agents can use the same calculations.
- `app/services/recommendation_service.py` coordinates venue scores and rankings. `app/services/venue_service.py` assembles outdoor evidence. Both call the existing repositories, and the request path reads only stored observations.

See [Stage 5 geospatial discovery](stage-05-geospatial.md), [Stage 6 scoring and validation](stage-06-scoring.md), and the [HTTP contracts](api.md#air-quality-scoring-and-venue-recommendations).
