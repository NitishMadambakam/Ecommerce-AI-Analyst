import logging

from unittest.mock import patch

from fastapi import FastAPI

from fastapi.testclient import TestClient

from backend.main import app

from backend.schemas.response import (
    AnalyticsResponse,
    AnalyticsError
)

from backend.middleware.request_id import (
    RequestIDMiddleware
)

from backend.middleware.request_logging import (
    RequestLoggingMiddleware
)

from backend.middleware.error_handlers import (
    register_error_handlers
)


client = TestClient(app)

HEADER = "X-Response-Time-Ms"

LOGGER = "uvicorn.error"

ENDPOINT = "/api/v1/analytics/query"

MODULE = "backend.routes.analytics"


# ==========================================
# 1. RESPONSE TIME HEADER
# ==========================================

def test_response_time_header():

    response = client.get("/health")

    assert response.status_code == 200

    assert HEADER in response.headers


# ==========================================
# 2. VALID RESPONSE TIME
# ==========================================

def test_valid_response_time():

    response = client.get("/health")

    duration = float(response.headers[HEADER])

    assert duration >= 0


# ==========================================
# 3. REQUEST ID PRESERVED
# ==========================================

def test_request_id_preserved():

    response = client.get("/health")

    assert "X-Request-ID" in response.headers

    assert HEADER in response.headers


# ==========================================
# 4. SUCCESSFUL REQUEST LOGGING
# ==========================================

def test_successful_request_logging(caplog):

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER
    ):

        response = client.get("/health")

    assert response.status_code == 200

    assert "GET /health" in caplog.text

    assert "Status: 200" in caplog.text

    assert "Duration:" in caplog.text


# ==========================================
# 5. REQUEST ID LOGGING
# ==========================================

def test_request_id_logging(caplog):

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER
    ):

        response = client.get("/health")

    request_id = response.headers["X-Request-ID"]

    assert request_id in caplog.text


# ==========================================
# 6. CLIENT ERROR LOGGING
# ==========================================

def test_client_error_logging(caplog):

    with caplog.at_level(
        logging.WARNING,
        logger=LOGGER
    ):

        response = client.get(
            "/nonexistent-endpoint"
        )

    assert response.status_code == 404

    assert "Status: 404" in caplog.text

    assert HEADER in response.headers


# ==========================================
# 7. VALIDATION ERROR LOGGING
# ==========================================

def test_validation_error_logging(caplog):

    with caplog.at_level(
        logging.WARNING,
        logger=LOGGER
    ):

        response = client.post(
            ENDPOINT,
            json={
                "question": ""
            }
        )

    assert response.status_code == 422

    assert "Status: 422" in caplog.text

    assert HEADER in response.headers


# ==========================================
# 8. SERVER ERROR LOGGING
# ==========================================

def test_server_error_logging(caplog):

    service_response = AnalyticsResponse(
        request_id="internal-test-id",
        question="Total orders",
        status="error",
        message="Application error.",
        error=AnalyticsError(
            error_code="APPLICATION_ERROR",
            message="Application error.",
            retryable=False
        )
    )

    with patch(
        f"{MODULE}.analytics_service.execute",
        return_value=service_response
    ):

        with caplog.at_level(
            logging.ERROR,
            logger=LOGGER
        ):

            response = client.post(
                ENDPOINT,
                json={
                    "question": "Total orders"
                }
            )

    assert response.status_code == 500

    assert "Status: 500" in caplog.text

    assert HEADER in response.headers


# ==========================================
# 9. REQUEST BODY PROTECTION
# ==========================================

def test_request_body_protection(caplog):

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER
    ):

        response = client.post(
            ENDPOINT,
            json={
                "question": "Total orders",
                "unknown_field": "secret123"
            }
        )

    assert response.status_code == 422

    assert "secret123" not in caplog.text


# ==========================================
# 10. QUERY PARAMETER PROTECTION
# ==========================================

def test_query_parameter_protection(caplog):

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER
    ):

        response = client.get(
            "/health?token=secret123"
        )

    assert response.status_code == 200

    assert "secret123" not in caplog.text


# ==========================================
# 11. UNEXPECTED EXCEPTION LOGGING
# ==========================================

def test_unexpected_exception_logging(caplog):

    test_app = FastAPI(debug=False)

    test_app.add_middleware(
        RequestLoggingMiddleware
    )

    test_app.add_middleware(
        RequestIDMiddleware
    )

    register_error_handlers(test_app)

    @test_app.get("/failure")
    def failure():

        raise RuntimeError(
            "Unexpected internal error."
        )

    test_client = TestClient(
        test_app,
        raise_server_exceptions=False
    )

    with caplog.at_level(
        logging.ERROR,
        logger=LOGGER
    ):

        response = test_client.get("/failure")

    assert response.status_code == 500

    assert "Status: 500" in caplog.text

    assert "X-Request-ID" in response.headers

    assert (
        response.headers["X-Request-ID"]
        in caplog.text
    )