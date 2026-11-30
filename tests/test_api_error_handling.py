from unittest.mock import patch

import pytest

from fastapi import FastAPI

from fastapi.testclient import TestClient

from backend.main import app

from backend.schemas.response import (
    AnalyticsResponse,
    AnalyticsError
)

from backend.services.status_mapper import (
    status_mapper
)

from backend.middleware.error_handlers import (
    register_error_handlers
)


client = TestClient(app)

ENDPOINT = "/api/v1/analytics/query"

MODULE = "backend.routes.analytics"


# ==========================================
# RESPONSE BUILDER
# ==========================================

def build_response(
    status,
    error_code=None
):

    error = None

    if error_code:

        error = AnalyticsError(
            error_code=error_code,
            message="Test error.",
            retryable=False
        )

    return AnalyticsResponse(
        request_id="test-001",
        question="Total orders",
        status=status,
        message="Test response.",
        error=error
    )


# ==========================================
# 1. HTTP STATUS MAPPING
# ==========================================

@pytest.mark.parametrize(
    "status,error_code,expected",
    [
        ("success", None, 200),
        ("clarification", None, 200),
        ("unsupported", None, 422),
        (
            "validation_failed",
            "SQL_VALIDATION_ERROR",
            422
        ),
        (
            "error",
            "RATE_LIMIT_EXCEEDED",
            429
        ),
        (
            "error",
            "APPLICATION_ERROR",
            500
        ),
        (
            "execution_failed",
            "QUERY_EXECUTION_ERROR",
            500
        ),
        (
            "error",
            "LLM_ERROR",
            502
        ),
        (
            "error",
            "INVALID_LLM_RESPONSE",
            502
        ),
        (
            "error",
            "DATABASE_CONNECTION_ERROR",
            503
        ),
        (
            "error",
            "LLM_SERVICE_UNAVAILABLE",
            503
        ),
        (
            "execution_failed",
            "QUERY_TIMEOUT",
            504
        ),
        (
            "error",
            "LLM_TIMEOUT",
            504
        ),
        (
            "error",
            "UNKNOWN_ERROR",
            500
        )
    ]
)
def test_status_mapping(
    status,
    error_code,
    expected
):

    response = build_response(
        status,
        error_code
    )

    assert (
        status_mapper.get_status_code(response)
        == expected
    )


# ==========================================
# 2. INVALID RESPONSE TYPE
# ==========================================

def test_invalid_response_type():

    with pytest.raises(TypeError):

        status_mapper.get_status_code({})


# ==========================================
# 3. API ERROR STATUS INTEGRATION
# ==========================================

@pytest.mark.parametrize(
    "status,error_code,expected",
    [
        ("unsupported", None, 422),
        ("error", "RATE_LIMIT_EXCEEDED", 429),
        ("error", "APPLICATION_ERROR", 500),
        ("error", "LLM_ERROR", 502),
        (
            "error",
            "DATABASE_CONNECTION_ERROR",
            503
        ),
        (
            "execution_failed",
            "QUERY_TIMEOUT",
            504
        )
    ]
)
def test_api_error_status(
    status,
    error_code,
    expected
):

    service_response = build_response(
        status,
        error_code
    )

    with patch(
        f"{MODULE}.analytics_service.execute",
        return_value=service_response
    ):

        response = client.post(
            ENDPOINT,
            json={
                "question": "Total orders"
            }
        )

    assert response.status_code == expected

    assert response.json()["status"] == status

    assert response.json()["request_id"] == (
        response.headers["X-Request-ID"]
    )


# ==========================================
# 4. REQUEST VALIDATION ERROR
# ==========================================

def test_request_validation_error():

    response = client.post(
        ENDPOINT,
        json={
            "question": ""
        }
    )

    assert response.status_code == 422

    payload = response.json()

    assert payload["status"] == "error"

    assert payload["error"]["error_code"] == (
        "REQUEST_VALIDATION_ERROR"
    )

    assert len(payload["details"]) > 0


# ==========================================
# 5. VALIDATION INPUT PROTECTION
# ==========================================

def test_validation_input_protection():

    response = client.post(
        ENDPOINT,
        json={
            "question": "Total orders",
            "unknown_field": "secret123"
        }
    )

    assert response.status_code == 422

    assert "secret123" not in response.text


# ==========================================
# 6. UNEXPECTED APPLICATION ERROR
# ==========================================

def test_unexpected_application_error():

    test_app = FastAPI(debug=False)

    register_error_handlers(test_app)

    @test_app.get("/failure")
    def failure():

        raise RuntimeError(
            "Internal password=secret123"
        )

    test_client = TestClient(
        test_app,
        raise_server_exceptions=False
    )

    response = test_client.get("/failure")

    assert response.status_code == 500

    payload = response.json()

    assert payload["error"]["error_code"] == (
        "INTERNAL_SERVER_ERROR"
    )

    assert "secret123" not in response.text