from uuid import UUID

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

from backend.middleware.error_handlers import (
    register_error_handlers
)


client = TestClient(app)

HEADER = "X-Request-ID"

ENDPOINT = "/api/v1/analytics/query"

MODULE = "backend.routes.analytics"


# ==========================================
# 1. REQUEST ID HEADER
# ==========================================

def test_request_id_header():

    response = client.get("/health")

    assert response.status_code == 200

    assert HEADER in response.headers


# ==========================================
# 2. VALID UUID
# ==========================================

def test_valid_uuid():

    response = client.get("/health")

    request_id = response.headers[HEADER]

    assert UUID(request_id).version == 4


# ==========================================
# 3. UNIQUE REQUEST IDS
# ==========================================

def test_unique_request_ids():

    first = client.get("/health")

    second = client.get("/health")

    assert (
        first.headers[HEADER]
        != second.headers[HEADER]
    )


# ==========================================
# 4. CLIENT REQUEST ID NOT TRUSTED
# ==========================================

def test_client_request_id_not_trusted():

    response = client.get(
        "/health",
        headers={
            HEADER: "client-generated-id"
        }
    )

    assert response.headers[HEADER] != (
        "client-generated-id"
    )

    assert UUID(
        response.headers[HEADER]
    ).version == 4


# ==========================================
# 5. ANALYTICS RESPONSE ID
# ==========================================

def test_analytics_response_id():

    service_response = AnalyticsResponse(
        request_id="internal-workflow-id",
        question="Total orders",
        status="success",
        message="Completed.",
        answer="Total orders: 100,000."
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

    assert response.status_code == 200

    assert response.json()["request_id"] == (
        response.headers[HEADER]
    )

    # Original service response must remain unchanged.

    assert service_response.request_id == (
        "internal-workflow-id"
    )


# ==========================================
# 6. VALIDATION ERROR REQUEST ID
# ==========================================

def test_validation_error_request_id():

    response = client.post(
        ENDPOINT,
        json={
            "question": ""
        }
    )

    assert response.status_code == 422

    assert response.json()["request_id"] == (
        response.headers[HEADER]
    )


# ==========================================
# 7. WORKFLOW ERROR REQUEST ID
# ==========================================

def test_workflow_error_request_id():

    service_response = AnalyticsResponse(
        request_id="internal-error-id",
        question="Total orders",
        status="error",
        message="Unable to process request.",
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

        response = client.post(
            ENDPOINT,
            json={
                "question": "Total orders"
            }
        )

    assert response.status_code == 500

    assert response.json()["request_id"] == (
        response.headers[HEADER]
    )


# ==========================================
# 8. UNEXPECTED ERROR REQUEST ID
# ==========================================

def test_unexpected_error_request_id():

    test_app = FastAPI(debug=False)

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

    response = test_client.get("/failure")

    assert response.status_code == 500

    assert HEADER in response.headers

    assert response.json()["request_id"] == (
        response.headers[HEADER]
    )


# ==========================================
# 9. NOT FOUND RESPONSE REQUEST ID
# ==========================================

def test_not_found_request_id():

    response = client.get(
        "/nonexistent-endpoint"
    )

    assert response.status_code == 404

    assert HEADER in response.headers


# ==========================================
# 10. METHOD NOT ALLOWED REQUEST ID
# ==========================================

def test_method_not_allowed_request_id():

    response = client.get(ENDPOINT)

    assert response.status_code == 405

    assert HEADER in response.headers