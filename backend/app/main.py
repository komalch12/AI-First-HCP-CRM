from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1.router import api_router
from app.core.database import engine
from app.models.base import Base

from app.core.logging_config import setup_logging
from app.core.exceptions import setup_exception_handlers
from app.middleware.http_logging import HTTPLoggingMiddleware

# 1. Centralize Logging configurations
setup_logging()

# Automatically create tables in development (if any models are imported and registered)
Base.metadata.create_all(bind=engine)

# 2. Customize OpenAPI swagger details
app = FastAPI(
    title="Pharmalink AI-First CRM (HCP)",
    description="Enterprise API Gateway orchestrating Medical Science Liaison (MSL) activities, HCP directory mapping, scientific exchanges, and LangGraph-powered AI copilot queries.",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 3. Mount Custom HTTP Logging Middleware
app.add_middleware(HTTPLoggingMiddleware)

# CORS configuration
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# 4. Register Centralized Exception Handlers
setup_exception_handlers(app)


@app.get("/")
def root_endpoint():
    """Root redirect / landing metadata endpoint."""
    return {
        "message": f"Welcome to {settings.PROJECT_NAME}",
        "docs_url": "/docs",
        "api_v1_prefix": settings.API_V1_STR,
    }


app.include_router(api_router, prefix=settings.API_V1_STR)
