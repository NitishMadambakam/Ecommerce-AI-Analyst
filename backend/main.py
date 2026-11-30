import os

from dotenv import load_dotenv

from fastapi import FastAPI

from fastapi.responses import JSONResponse

from backend.routes.usage import (
    router as usage_router
)

from backend.routes.metadata import (
    router as metadata_router
)

from backend.routes.health import (
    router as health_router
)

from backend.routes.analytics import (
    router as analytics_router
)

from backend.middleware.error_handlers import (
    register_error_handlers
)

from backend.middleware.request_id import (
    RequestIDMiddleware
)

# ==========================================
# LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

API_NAME = os.getenv(
    "API_NAME",
    "Ecommerce AI Analyst"
)

API_VERSION = os.getenv(
    "API_VERSION",
    "1.0.0"
)

API_DEBUG = (
    os.getenv("API_DEBUG", "false").lower()
    == "true"
)


# ==========================================
# INITIALIZE FASTAPI
# ==========================================

app = FastAPI(
    title=API_NAME,
    version=API_VERSION,
    description=(
        "Multi-Agent Natural Language to SQL "
        "Analytics API powered by LangGraph, "
        "Gemini and MySQL."
    ),
    debug=API_DEBUG,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

from backend.middleware.request_logging import (
    RequestLoggingMiddleware
)

# ==========================================
# REGISTER MIDDLEWARE
# ==========================================

app.add_middleware(RequestLoggingMiddleware)

app.add_middleware(RequestIDMiddleware)

# ==========================================
# REGISTER ERROR HANDLERS
# ==========================================

register_error_handlers(app)

# ==========================================
# REGISTER API ROUTERS
# ==========================================

app.include_router(analytics_router)

app.include_router(health_router)

app.include_router(metadata_router)

app.include_router(usage_router)

# ==========================================
# ROOT ENDPOINT
# ==========================================

@app.get(
    "/",
    tags=["System"],
    summary="API information"
)
def root():

    return JSONResponse(
        content={
            "application": API_NAME,
            "version": API_VERSION,
            "status": "running",
            "documentation": "/docs"
        }
    )


# ==========================================
# HEALTH ENDPOINT
# ==========================================

@app.get(
    "/health",
    tags=["System"],
    summary="Application health check"
)
def health_check():

    return {
        "status": "healthy",
        "service": API_NAME,
        "version": API_VERSION
    }