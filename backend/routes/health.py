from fastapi import APIRouter

from fastapi.responses import JSONResponse

from backend.services.health_service import (
    health_service
)


router = APIRouter(
    tags=["System"]
)


# ==========================================
# READINESS ENDPOINT
# ==========================================

@router.get(
    "/ready",
    summary="Application readiness check",
    responses={
        200: {
            "description": "Application is ready"
        },
        503: {
            "description": "Application is not ready"
        }
    }
)
def readiness_check():

    result = health_service.check_readiness()

    status_code = (
        200
        if result["status"] == "ready"
        else 503
    )

    return JSONResponse(
        content=result,
        status_code=status_code
    )