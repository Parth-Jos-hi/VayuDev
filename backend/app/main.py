from fastapi import FastAPI
from app.core.config import settings
from app.api.auth import router as auth_router
from app.api.air_quality import router as air_quality_router
from app.api.recommendations import router as recommendation_router
from app.api.venues import router as venue_router
from app.api.routing import router as routing_router
from app.api.agent import router as agent_router
app = FastAPI(
    title=settings.name,
    description="VayuDev Air Quality Monitoring and Recommendation API",
    version=settings.version
)
app.include_router(auth_router,
            prefix = "/api/v1")
app.include_router(air_quality_router, prefix="/api/v1")
app.include_router(venue_router, prefix="/api/v1")
app.include_router(recommendation_router, prefix="/api/v1")
app.include_router(routing_router, prefix="/api/v1")
app.include_router(agent_router, prefix="/api/v1")

@app.get("/api/v1/health")
def root():
    return {
        "status": "ok",
        "message": "VayuDev API is running"
    }
