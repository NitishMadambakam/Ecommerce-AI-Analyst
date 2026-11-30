import logging

from threading import Lock

from time import perf_counter

from uuid import uuid4

from backend.schemas.request import AnalyticsRequest

from backend.schemas.response import (
    AnalyticsResponse,
    AnalyticsError,
    AnalyticsPerformance
)

from backend.services.response_mapper import (
    response_mapper
)

from workflow.graph_service import graph_service


logger = logging.getLogger(__name__)


# ==========================================
# SHARED EXECUTION LOCK
# ==========================================

_execution_lock = Lock()


# ==========================================
# ANALYTICS SERVICE
# ==========================================

class AnalyticsService:

    def execute(
        self,
        request: AnalyticsRequest
    ) -> AnalyticsResponse:

        # ==========================================
        # VALIDATE REQUEST
        # ==========================================

        if not isinstance(request, AnalyticsRequest):

            raise TypeError(
                "Expected an AnalyticsRequest instance."
            )

        start_time = perf_counter()

        try:

            # ==========================================
            # PREVENT CONCURRENT WORKFLOW EXECUTION
            # ==========================================

            with _execution_lock:

                # ==========================================
                # EXECUTE LANGGRAPH WORKFLOW
                # ==========================================

                pipeline_response = graph_service.run(
                    question=request.question,
                    reference_date=request.reference_date,
                    max_sql_retries=request.max_sql_retries
                )

                # ==========================================
                # MAP INTERNAL RESPONSE
                # ==========================================

                response = response_mapper.map_response(
                    pipeline_response
                )

            logger.info(
                "Analytics completed. Request ID: %s | Status: %s",
                response.request_id,
                response.status
            )

            return response

        except Exception:

            logger.exception(
                "Unexpected analytics service failure."
            )

            return AnalyticsResponse(
                request_id=str(uuid4()),
                question=request.question,
                status="error",
                message=(
                    "An unexpected analytics service "
                    "error occurred."
                ),
                error=AnalyticsError(
                    error_code="ANALYTICS_SERVICE_ERROR",
                    message=(
                        "Unable to process the analytics request."
                    ),
                    stage="service",
                    retryable=False
                ),
                performance=AnalyticsPerformance(
                    total_seconds=round(
                        perf_counter() - start_time,
                        4
                    )
                )
            )


# ==========================================
# SHARED INSTANCE
# ==========================================

analytics_service = AnalyticsService()