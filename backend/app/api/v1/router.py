from fastapi import APIRouter

from app.api.v1.endpoints import auth, hcps, interactions, tasks, agent

api_router = APIRouter()


@api_router.get("/", tags=["System"])
def api_root():
    """API Root metadata endpoint."""
    return {
        "message": "Welcome to AI-CRM API v1",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


@api_router.get("/health", tags=["System"])
def health_check():
    """Health check endpoint to verify system and API router loading."""
    return {"status": "healthy", "service": "AI-CRM Backend API"}


api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(hcps.router, prefix="/hcps", tags=["HCPs"])
api_router.include_router(interactions.router, prefix="/interactions", tags=["Interactions"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
api_router.include_router(agent.router, prefix="/agent", tags=["Agent"])

