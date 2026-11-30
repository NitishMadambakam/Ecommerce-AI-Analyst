import logging

from fastapi import FastAPI, Request

from fastapi.exceptions import RequestValidationError

from fastapi.responses import JSONResponse

from backend.middleware.request_id import (
    get_request_id,
    REQUEST_ID_HEADER
)


logger = logging.getLogger(__name__)


# ==========================================
# REQUEST VALIDATION ERROR HANDLER
# ==========================================

async def validation_error_handler(
    request: Request,
    exc: RequestValidationError
):

    request_id = get_request_id(request)

    errors = []

    for error in exc.errors():

        errors.append({
            "field": ".".join(
                str(item)
                for item in error.get("loc", [])
            ),
            "type": error.get(
                "type",
                "validation_error"
            ),
            "message": "Invalid or missing value."
        })

    return JSONResponse(
        status_code=422,
        headers={
            REQUEST_ID_HEADER: request_id
        },
        content={
            "request_id": request_id,
            "status": "error",
            "message": "Request validation failed.",
            "error": {
                "error_code": "REQUEST_VALIDATION_ERROR",
                "message": "Invalid request parameters.",
                "retryable": False
            },
            "details": errors
        }
    )


# ==========================================
# UNEXPECTED APPLICATION ERROR HANDLER
# ==========================================

async def unexpected_error_handler(
    request: Request,
    exc: Exception
):

    request_id = get_request_id(request)

    logger.error(
        "Unhandled API exception. Request ID: %s | Type: %s",
        request_id,
        type(exc).__name__
    )

    return JSONResponse(
        status_code=500,
        headers={
            REQUEST_ID_HEADER: request_id
        },
        content={
            "request_id": request_id,
            "status": "error",
            "message": (
                "An unexpected application error occurred."
            ),
            "error": {
                "error_code": "INTERNAL_SERVER_ERROR",
                "message": "Unable to process the request.",
                "retryable": False
            }
        }
    )


# ==========================================
# REGISTER ERROR HANDLERS
# ==========================================

def register_error_handlers(app: FastAPI):

    app.add_exception_handler(
        RequestValidationError,
        validation_error_handler
    )

    app.add_exception_handler(
        Exception,
        unexpected_error_handler
    )