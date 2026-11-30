from unittest.mock import patch

import pytest

from fastapi.testclient import TestClient

from backend.main import app

from backend.schemas.response import (
    AnalyticsResponse,
    AnalyticsData,
    AnalyticsError,
    ChartRecommendation
)


client = TestClient(app)

ENDPOINT = "/api/v1/analytics/query"

MODULE = "backend.routes.analytics"


# ==========================================
# SUCCESS RESPONSE FIXTURE
# ==========================================

@pytest.fixture
def success_response():

    return AnalyticsResponse(
        request_id="test-001",
        question="Total orders",
        status="success",
        message="Analytics completed.",
        answer="Total orders: 100,000.",
        sql=(
            "SELECT COUNT(DISTINCT order_id) "
            "AS total_orders FROM orders LIMIT 1000"
        ),
        data=AnalyticsData(
            columns=["total_orders"],
            rows=[
                {"total_orders": 100000}
            ],
            row_count=1
        ),
        chart=ChartRecommendation(
            chart_type="kpi",
            chart_title="Total Orders",
            y_axis="total_orders"
        )
    )


# ==========================================
# 1. SUCCESSFUL API REQUEST
# ==========================================

def test_successful_query(success_response):

    with patch(
        f"{MODULE}.analytics_service.execute",
        return_value=success_response
    ) as mock_service:

        response = client.post(
            ENDPOINT,
            json={
                "question": "Total orders"
            }
        )

    assert response.status_code == 200

    payload = response.json()

    assert payload["status"] == "success"

    assert payload["data"]["row_count"] == 1

    assert (
        payload["data"]["rows"][0]["total_orders"]
        == 100000
    )

    mock_service.assert_called_once()


# ==========================================
# 2. REQUEST PARAMETER FORWARDING
# ==========================================

def test_request_parameters(success_response):

    with patch(
        f"{MODULE}.analytics_service.execute",
        return_value=success_response
    ) as mock_service:

        response = client.post(
            ENDPOINT,
            json={
                "question": "Total orders",
                "reference_date": "2026-11-28",
                "max_sql_retries": 3
            }
        )

    assert response.status_code == 200

    request = mock_service.call_args.args[0]

    assert request.question == "Total orders"

    assert str(request.reference_date) == (
        "2026-11-28"
    )

    assert request.max_sql_retries == 3


# ==========================================
# 3. INVALID REQUEST VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": None},
        {"question": 123},
        {"question": "a" * 2001},
        {
            "question": "Total orders",
            "max_sql_retries": -1
        },
        {
            "question": "Total orders",
            "max_sql_retries": 4
        },
        {
            "question": "Total orders",
            "max_sql_retries": True
        },
        {
            "question": "Total orders",
            "reference_date": "invalid-date"
        },
        {
            "question": "Total orders",
            "unknown_field": "test"
        }
    ]
)
def test_invalid_request(payload):

    with patch(
        f"{MODULE}.analytics_service.execute"
    ) as mock_service:

        response = client.post(
            ENDPOINT,
            json=payload
        )

    assert response.status_code == 422

    mock_service.assert_not_called()


# ==========================================
# 4. CLARIFICATION RESPONSE
# ==========================================

def test_clarification_response():

    service_response = AnalyticsResponse(
        request_id="test-002",
        question="Who is the best seller?",
        status="clarification",
        message="Clarification required.",
        clarification_question=(
            "Best seller by revenue or units sold?"
        )
    )

    with patch(
        f"{MODULE}.analytics_service.execute",
        return_value=service_response
    ):

        response = client.post(
            ENDPOINT,
            json={
                "question": "Who is the best seller?"
            }
        )

    assert response.status_code == 200

    payload = response.json()

    assert payload["status"] == "clarification"

    assert payload["clarification_question"] is not None

    assert payload["data"] is None


# ==========================================
# 5. UNSUPPORTED QUESTION
# ==========================================

def test_unsupported_response():

    service_response = AnalyticsResponse(
        request_id="test-003",
        question="Delete all customers",
        status="unsupported",
        message="Unsupported question."
    )

    with patch(
        f"{MODULE}.analytics_service.execute",
        return_value=service_response
    ):

        response = client.post(
            ENDPOINT,
            json={
                "question": "Delete all customers"
            }
        )

    assert response.status_code == 422

    payload = response.json()

    assert payload["status"] == "unsupported"

    assert payload["sql"] is None

    assert payload["data"] is None


# ==========================================
# 6. SERVICE ERROR RESPONSE
# ==========================================

def test_service_error():

    service_response = AnalyticsResponse(
        request_id="test-004",
        question="Total orders",
        status="error",
        message="Analytics service failed.",
        error=AnalyticsError(
            error_code="ANALYTICS_SERVICE_ERROR",
            message="Unable to process request.",
            stage="service",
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

    payload = response.json()

    assert payload["status"] == "error"

    assert payload["error"]["error_code"] == (
        "ANALYTICS_SERVICE_ERROR"
    )


# ==========================================
# 7. INVALID HTTP METHOD
# ==========================================

def test_invalid_http_method():

    response = client.get(ENDPOINT)

    assert response.status_code == 405


# ==========================================
# 8. OPENAPI REGISTRATION
# ==========================================

def test_openapi_registration():

    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert ENDPOINT in schema["paths"]

    assert "post" in schema["paths"][ENDPOINT]


# ==========================================
# 9. ROOT ENDPOINT REGRESSION
# ==========================================

def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200

    assert response.json()["status"] == "running"


# ==========================================
# 10. HEALTH ENDPOINT REGRESSION
# ==========================================

def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"