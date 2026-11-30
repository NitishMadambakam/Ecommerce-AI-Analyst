from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient

from backend.main import app

from backend.services.health_service import (
    health_service
)


client = TestClient(app)

MODULE = "backend.services.health_service"


# ==========================================
# 1. DATABASE CONNECTION SUCCESS
# ==========================================

def test_database_healthy():

    engine = MagicMock()

    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    connection.execute.return_value.scalar_one.return_value = 1

    with patch(
        f"{MODULE}.get_readonly_engine",
        return_value=engine
    ):

        result = health_service.check_database()

    assert result["status"] == "healthy"

    assert result["response_time_seconds"] >= 0

    engine.dispose.assert_called_once()


# ==========================================
# 2. DATABASE CONNECTION FAILURE
# ==========================================

def test_database_unhealthy():

    with patch(
        f"{MODULE}.get_readonly_engine",
        side_effect=RuntimeError(
            "Database connection failed."
        )
    ):

        result = health_service.check_database()

    assert result["status"] == "unhealthy"

    assert result["message"] == (
        "Database is unavailable."
    )


# ==========================================
# 3. DATABASE QUERY FAILURE
# ==========================================

def test_database_query_failure():

    engine = MagicMock()

    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    connection.execute.side_effect = RuntimeError(
        "Query failed."
    )

    with patch(
        f"{MODULE}.get_readonly_engine",
        return_value=engine
    ):

        result = health_service.check_database()

    assert result["status"] == "unhealthy"

    engine.dispose.assert_called_once()


# ==========================================
# 4. APPLICATION READY
# ==========================================

def test_application_ready():

    with patch.object(
        health_service,
        "check_database",
        return_value={
            "status": "healthy",
            "response_time_seconds": 0.01
        }
    ):

        response = client.get("/ready")

    assert response.status_code == 200

    payload = response.json()

    assert payload["status"] == "ready"

    assert (
        payload["checks"]["database"]["status"]
        == "healthy"
    )


# ==========================================
# 5. APPLICATION NOT READY
# ==========================================

def test_application_not_ready():

    with patch.object(
        health_service,
        "check_database",
        return_value={
            "status": "unhealthy",
            "message": "Database is unavailable."
        }
    ):

        response = client.get("/ready")

    assert response.status_code == 503

    assert response.json()["status"] == "not_ready"


# ==========================================
# 6. INTERNAL ERROR PROTECTION
# ==========================================

def test_internal_error_protection():

    with patch(
        f"{MODULE}.get_readonly_engine",
        side_effect=RuntimeError(
            "password=secret123"
        )
    ):

        response = client.get("/ready")

    assert response.status_code == 503

    assert "secret123" not in response.text


# ==========================================
# 7. LIVENESS ENDPOINT REGRESSION
# ==========================================

def test_liveness_endpoint():

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


# ==========================================
# 8. OPENAPI REGISTRATION
# ==========================================

def test_readiness_registration():

    response = client.get("/openapi.json")

    assert response.status_code == 200

    assert "/ready" in response.json()["paths"]