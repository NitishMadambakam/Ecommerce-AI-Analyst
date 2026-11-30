from unittest.mock import patch

import pytest

from fastapi.testclient import TestClient

from backend.main import app

from backend.services.usage_service import (
    usage_service
)


client = TestClient(app)

MODULE = "backend.services.usage_service"

ENDPOINT = "/api/v1/usage"


# ==========================================
# MOCK USAGE STATISTICS
# ==========================================

MOCK_USAGE = {
    "total_requests": 10,
    "successful_requests": 9,
    "failed_requests": 1,
    "input_tokens": 25000,
    "output_tokens": 5000,
    "total_tokens": 30000
}

MOCK_RATE_LIMITS = {
    "requests_per_minute": 15,
    "tokens_per_minute": 250000,
    "requests_per_day": 500
}


@pytest.fixture
def mock_usage():

    with patch(
        f"{MODULE}.llm_service.get_usage_summary",
        return_value=MOCK_USAGE
    ):

        with patch(
            f"{MODULE}.llm_service.get_rate_limit_summary",
            return_value=MOCK_RATE_LIMITS
        ):

            yield


# ==========================================
# 1. USAGE STATISTICS
# ==========================================

def test_usage_statistics(mock_usage):

    result = usage_service.get_usage()

    usage = result["usage"]

    assert usage["total_requests"] == 10

    assert usage["successful_requests"] == 9

    assert usage["failed_requests"] == 1


# ==========================================
# 2. TOKEN STATISTICS
# ==========================================

def test_token_statistics(mock_usage):

    result = usage_service.get_usage()

    usage = result["usage"]

    assert usage["input_tokens"] == 25000

    assert usage["output_tokens"] == 5000

    assert usage["total_tokens"] == 30000


# ==========================================
# 3. SUCCESS RATE
# ==========================================

def test_success_rate(mock_usage):

    result = usage_service.get_usage()

    assert (
        result["usage"]["success_rate_percent"]
        == 90.0
    )


# ==========================================
# 4. ZERO REQUESTS
# ==========================================

def test_zero_requests():

    with patch(
        f"{MODULE}.llm_service.get_usage_summary",
        return_value={
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0
        }
    ):

        with patch(
            f"{MODULE}.llm_service.get_rate_limit_summary",
            return_value=MOCK_RATE_LIMITS
        ):

            result = usage_service.get_usage()

    assert result["usage"]["total_requests"] == 0

    assert result["usage"]["success_rate_percent"] == 0.0


# ==========================================
# 5. RATE LIMIT STATISTICS
# ==========================================

def test_rate_limit_statistics(mock_usage):

    result = usage_service.get_usage()

    assert result["rate_limits"] == MOCK_RATE_LIMITS


# ==========================================
# 6. TRACKING SCOPE
# ==========================================

def test_tracking_scope(mock_usage):

    result = usage_service.get_usage()

    assert result["tracking"]["scope"] == (
        "current_process"
    )

    assert result["tracking"]["persistent"] is False

    assert result["tracking"]["provider_verified"] is False


# ==========================================
# 7. SUCCESSFUL API REQUEST
# ==========================================

def test_usage_endpoint(mock_usage):

    response = client.get(ENDPOINT)

    assert response.status_code == 200

    payload = response.json()

    assert payload["usage"]["total_requests"] == 10

    assert payload["usage"]["total_tokens"] == 30000

    assert payload["rate_limits"] == MOCK_RATE_LIMITS


# ==========================================
# 8. USAGE SERVICE FAILURE
# ==========================================

def test_usage_failure():

    with patch(
        f"{MODULE}.llm_service.get_usage_summary",
        side_effect=RuntimeError(
            "Usage tracker unavailable."
        )
    ):

        response = client.get(ENDPOINT)

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "LLM usage statistics are unavailable."
    )


# ==========================================
# 9. RATE LIMIT SERVICE FAILURE
# ==========================================

def test_rate_limit_failure():

    with patch(
        f"{MODULE}.llm_service.get_usage_summary",
        return_value=MOCK_USAGE
    ):

        with patch(
            f"{MODULE}.llm_service.get_rate_limit_summary",
            side_effect=RuntimeError(
                "Rate limiter unavailable."
            )
        ):

            response = client.get(ENDPOINT)

    assert response.status_code == 503


# ==========================================
# 10. INTERNAL ERROR PROTECTION
# ==========================================

def test_internal_error_protection():

    with patch(
        f"{MODULE}.llm_service.get_usage_summary",
        side_effect=RuntimeError(
            "api_key=secret123"
        )
    ):

        response = client.get(ENDPOINT)

    assert response.status_code == 503

    assert "secret123" not in response.text


# ==========================================
# 11. OPENAPI REGISTRATION
# ==========================================

def test_usage_registration():

    response = client.get("/openapi.json")

    assert response.status_code == 200

    assert ENDPOINT in response.json()["paths"]


# ==========================================
# 12. INVALID HTTP METHOD
# ==========================================

def test_invalid_http_method():

    response = client.post(ENDPOINT)

    assert response.status_code == 405