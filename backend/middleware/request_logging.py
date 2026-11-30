import logging

from time import perf_counter

from fastapi import Request

from starlette.middleware.base import BaseHTTPMiddleware

from backend.middleware.request_id import get_request_id


logger = logging.getLogger("uvicorn.error")


# ==========================================
# RESPONSE TIME HEADER
# ==========================================

RESPONSE_TIME_HEADER = "X-Response-Time-Ms"


# ==========================================
# REQUEST LOGGING MIDDLEWARE
# ==========================================

class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(
        self,
        request: Request,
        call_next
    ):

        start_time = perf_counter()

        request_id = get_request_id(request)

        method = request.method

        path = request.url.path

        try:

            response = await call_next(request)

        except Exception:

            duration_ms = (
                perf_counter() - start_time
            ) * 1000

            logger.error(
                "Request ID: %s | %s %s | "
                "Status: 500 | Duration: %.2f ms",
                request_id,
                method,
                path,
                duration_ms
            )

            raise

        # ==========================================
        # CALCULATE RESPONSE TIME
        # ==========================================

        duration_ms = (
            perf_counter() - start_time
        ) * 1000

        response.headers[RESPONSE_TIME_HEADER] = (
            f"{duration_ms:.2f}"
        )

        # ==========================================
        # SELECT LOG LEVEL
        # ==========================================

        if response.status_code >= 500:

            log_level = logging.ERROR

        elif response.status_code >= 400:

            log_level = logging.WARNING

        else:

            log_level = logging.INFO

        # ==========================================
        # LOG REQUEST
        # ==========================================

        logger.log(
            log_level,
            "Request ID: %s | %s %s | "
            "Status: %s | Duration: %.2f ms",
            request_id,
            method,
            path,
            response.status_code,
            duration_ms
        )

        return response