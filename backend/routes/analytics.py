from fastapi import APIRouter, Request, Response

from backend.schemas.request import AnalyticsRequest

from backend.schemas.response import AnalyticsResponse

from backend.services.analytics_service import (
    analytics_service
)

from backend.services.status_mapper import (
    status_mapper
)

from backend.middleware.request_id import (
    get_request_id
)


# ==========================================
# ANALYTICS ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["Analytics"]
)


# ==========================================
# ANALYTICS ENDPOINT
# ==========================================

@router.post(
    "/query",
    response_model=AnalyticsResponse,
    summary="Execute a natural language analytics query",
    description=(
        "Converts a natural language question into "
        "validated SQL, executes it against the "
        "e-commerce database, and returns analytical results."
    )
)
def execute_analytics_query(
    request: AnalyticsRequest,
    response: Response,
    http_request: Request
) -> AnalyticsResponse:

    result = analytics_service.execute(request)

    response.status_code = (
        status_mapper.get_status_code(result)
    )

    # Synchronize the API response request ID.

    return result.model_copy(
        update={
            "request_id": get_request_id(http_request)
        }
    )