from unittest.mock import patch

import pytest

from fastapi.testclient import TestClient

from backend.main import app

from backend.services.metadata_service import (
    metadata_service
)


client = TestClient(app)

MODULE = "backend.services.metadata_service"

ENDPOINT = "/api/v1/metadata"


# ==========================================
# MOCK METADATA
# ==========================================

@pytest.fixture
def mock_metadata():

    with patch(
        f"{MODULE}.schema_registry.get_tables",
        return_value=[
            "orders",
            "customers",
            "products"
        ]
    ):

        with patch(
            f"{MODULE}.business_registry.get_metrics",
            return_value={
                "total_orders": {},
                "revenue": {},
                "gross_profit": {}
            }
        ):

            yield


# ==========================================
# 1. METADATA SERVICE
# ==========================================

def test_metadata_service(mock_metadata):

    result = metadata_service.get_metadata()

    assert result["database"]["dialect"] == "MySQL"

    assert result["database"]["total_tables"] == 3

    assert result["business"]["total_metrics"] == 3


# ==========================================
# 2. DATABASE TABLES
# ==========================================

def test_database_tables(mock_metadata):

    result = metadata_service.get_metadata()

    assert result["database"]["tables"] == [
        "customers",
        "orders",
        "products"
    ]


# ==========================================
# 3. BUSINESS METRICS
# ==========================================

def test_business_metrics(mock_metadata):

    result = metadata_service.get_metadata()

    assert result["business"]["metrics"] == [
        "gross_profit",
        "revenue",
        "total_orders"
    ]


# ==========================================
# 4. ANALYTICS CAPABILITIES
# ==========================================

def test_analytics_capabilities(mock_metadata):

    result = metadata_service.get_metadata()

    capabilities = result["capabilities"]

    assert capabilities["aggregation"] is True

    assert capabilities["trend"] is True

    assert capabilities["ranking"] is True

    assert capabilities["sql_validation"] is True

    assert capabilities["read_only"] is True


# ==========================================
# 5. SUPPORTED CHARTS
# ==========================================

def test_supported_charts(mock_metadata):

    result = metadata_service.get_metadata()

    assert set(result["supported_charts"]) == {
        "kpi",
        "table",
        "bar",
        "line",
        "pie",
        "scatter"
    }


# ==========================================
# 6. SUCCESSFUL API REQUEST
# ==========================================

def test_metadata_endpoint(mock_metadata):

    response = client.get(ENDPOINT)

    assert response.status_code == 200

    payload = response.json()

    assert payload["database"]["total_tables"] == 3

    assert payload["business"]["total_metrics"] == 3


# ==========================================
# 7. METADATA FAILURE
# ==========================================

def test_metadata_failure():

    with patch(
        f"{MODULE}.schema_registry.get_tables",
        side_effect=RuntimeError(
            "Database unavailable."
        )
    ):

        response = client.get(ENDPOINT)

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Analytics metadata is unavailable."
    )


# ==========================================
# 8. INTERNAL ERROR PROTECTION
# ==========================================

def test_internal_error_protection():

    with patch(
        f"{MODULE}.schema_registry.get_tables",
        side_effect=RuntimeError(
            "password=secret123"
        )
    ):

        response = client.get(ENDPOINT)

    assert response.status_code == 503

    assert "secret123" not in response.text


# ==========================================
# 9. OPENAPI REGISTRATION
# ==========================================

def test_metadata_registration():

    response = client.get("/openapi.json")

    assert response.status_code == 200

    assert ENDPOINT in response.json()["paths"]


# ==========================================
# 10. INVALID HTTP METHOD
# ==========================================

def test_invalid_http_method():

    response = client.post(ENDPOINT)

    assert response.status_code == 405