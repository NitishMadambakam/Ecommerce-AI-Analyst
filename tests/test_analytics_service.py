from datetime import date

from concurrent.futures import ThreadPoolExecutor

from threading import Lock

from time import sleep

from unittest.mock import patch

import pytest

from backend.schemas.request import AnalyticsRequest

from backend.schemas.response import AnalyticsResponse

from backend.services.analytics_service import (
    analytics_service,
    AnalyticsService
)

from core.agent_schemas import QueryPlan

from core.pipeline_schemas import PipelineResponse


MODULE = "backend.services.analytics_service"


# ==========================================
# TEST FIXTURES
# ==========================================

@pytest.fixture
def request_data():

    return AnalyticsRequest(
        question="What are the total orders?"
    )


@pytest.fixture
def mapped_response():

    return AnalyticsResponse(
        request_id="test-001",
        question="What are the total orders?",
        status="success",
        message="Completed.",
        answer="Total orders: 100,000."
    )


# ==========================================
# 1. SUCCESSFUL SERVICE EXECUTION
# ==========================================

def test_successful_execution(
    request_data,
    mapped_response
):

    with patch(
        f"{MODULE}.graph_service.run"
    ) as mock_graph:

        with patch(
            f"{MODULE}.response_mapper.map_response",
            return_value=mapped_response
        ) as mock_mapper:

            result = analytics_service.execute(
                request_data
            )

            assert result.status == "success"

            assert result.answer == (
                "Total orders: 100,000."
            )

            mock_graph.assert_called_once()

            mock_mapper.assert_called_once_with(
                mock_graph.return_value
            )


# ==========================================
# 2. REQUEST PARAMETER FORWARDING
# ==========================================

def test_request_parameter_forwarding(
    mapped_response
):

    request = AnalyticsRequest(
        question="Revenue last month",
        reference_date=date(2026, 11, 28),
        max_sql_retries=3
    )

    with patch(
        f"{MODULE}.graph_service.run"
    ) as mock_graph:

        with patch(
            f"{MODULE}.response_mapper.map_response",
            return_value=mapped_response
        ):

            analytics_service.execute(request)

            mock_graph.assert_called_once_with(
                question="Revenue last month",
                reference_date=date(2026, 11, 28),
                max_sql_retries=3
            )


# ==========================================
# 3. DEFAULT REQUEST PARAMETERS
# ==========================================

def test_default_parameters(
    request_data,
    mapped_response
):

    with patch(
        f"{MODULE}.graph_service.run"
    ) as mock_graph:

        with patch(
            f"{MODULE}.response_mapper.map_response",
            return_value=mapped_response
        ):

            analytics_service.execute(request_data)

            mock_graph.assert_called_once_with(
                question=request_data.question,
                reference_date=None,
                max_sql_retries=2
            )


# ==========================================
# 4. CLARIFICATION RESPONSE
# ==========================================

def test_clarification_response():

    request = AnalyticsRequest(
        question="Who is the best seller?"
    )

    pipeline_response = PipelineResponse(
        question=request.question,
        status="clarification",
        current_stage="planner",
        message="Clarification required.",
        plan=QueryPlan(
            intent="ranking",
            needs_clarification=True,
            clarification_question=(
                "Best seller by revenue or units sold?"
            )
        ),
        clarification_question=(
            "Best seller by revenue or units sold?"
        )
    )

    with patch(
        f"{MODULE}.graph_service.run",
        return_value=pipeline_response
    ):

        result = analytics_service.execute(request)

        assert result.status == "clarification"

        assert result.clarification_question == (
            "Best seller by revenue or units sold?"
        )

        assert result.sql is None

        assert result.data is None


# ==========================================
# 5. UNSUPPORTED QUESTION
# ==========================================

def test_unsupported_question():

    request = AnalyticsRequest(
        question="Delete all customers"
    )

    pipeline_response = PipelineResponse(
        question=request.question,
        status="unsupported",
        current_stage="planner",
        message="Unsupported question.",
        plan=QueryPlan(
            intent="unsupported"
        )
    )

    with patch(
        f"{MODULE}.graph_service.run",
        return_value=pipeline_response
    ):

        result = analytics_service.execute(request)

        assert result.status == "unsupported"

        assert result.sql is None

        assert result.data is None


# ==========================================
# 6. WORKFLOW EXCEPTION
# ==========================================

def test_workflow_exception(request_data):

    with patch(
        f"{MODULE}.graph_service.run",
        side_effect=RuntimeError(
            "Internal workflow failure."
        )
    ):

        result = analytics_service.execute(
            request_data
        )

        assert result.status == "error"

        assert result.error.error_code == (
            "ANALYTICS_SERVICE_ERROR"
        )

        assert result.error.stage == "service"

        assert result.data is None


# ==========================================
# 7. RESPONSE MAPPER EXCEPTION
# ==========================================

def test_mapper_exception(request_data):

    with patch(
        f"{MODULE}.graph_service.run"
    ):

        with patch(
            f"{MODULE}.response_mapper.map_response",
            side_effect=ValueError(
                "Mapping failed."
            )
        ):

            result = analytics_service.execute(
                request_data
            )

            assert result.status == "error"

            assert result.error.error_code == (
                "ANALYTICS_SERVICE_ERROR"
            )


# ==========================================
# 8. INTERNAL ERROR DETAILS NOT EXPOSED
# ==========================================

def test_internal_error_not_exposed(
    request_data
):

    sensitive_message = "Internal password=example123"

    with patch(
        f"{MODULE}.graph_service.run",
        side_effect=RuntimeError(
            sensitive_message
        )
    ):

        result = analytics_service.execute(
            request_data
        )

        payload = result.model_dump_json()

        assert sensitive_message not in payload

        assert "example123" not in payload


# ==========================================
# 9. INVALID REQUEST TYPE
# ==========================================

@pytest.mark.parametrize(
    "value",
    [None, {}, "Total orders", 123]
)
def test_invalid_request_type(value):

    with pytest.raises(TypeError):

        analytics_service.execute(value)


# ==========================================
# 10. ERROR RESPONSE PERFORMANCE
# ==========================================

def test_error_response_performance(
    request_data
):

    with patch(
        f"{MODULE}.graph_service.run",
        side_effect=RuntimeError("Test failure.")
    ):

        result = analytics_service.execute(
            request_data
        )

        assert result.performance.total_seconds >= 0

        assert result.request_id

        assert result.question == request_data.question


# ==========================================
# 11. LOCK RELEASE AFTER FAILURE
# ==========================================

def test_lock_release_after_failure(
    request_data,
    mapped_response
):

    with patch(
        f"{MODULE}.graph_service.run",
        side_effect=RuntimeError("Test failure.")
    ):

        first = analytics_service.execute(
            request_data
        )

        assert first.status == "error"

    with patch(
        f"{MODULE}.graph_service.run"
    ):

        with patch(
            f"{MODULE}.response_mapper.map_response",
            return_value=mapped_response
        ):

            second = analytics_service.execute(
                request_data
            )

            assert second.status == "success"


# ==========================================
# 12. CONCURRENT REQUEST PROTECTION
# ==========================================

def test_concurrent_request_protection(
    request_data,
    mapped_response
):

    active_requests = 0

    max_active_requests = 0

    counter_lock = Lock()

    def mock_workflow(**kwargs):

        nonlocal active_requests
        nonlocal max_active_requests

        with counter_lock:

            active_requests += 1

            max_active_requests = max(
                max_active_requests,
                active_requests
            )

        try:

            sleep(0.05)

            return object()

        finally:

            with counter_lock:

                active_requests -= 1

    with patch(
        f"{MODULE}.graph_service.run",
        side_effect=mock_workflow
    ):

        with patch(
            f"{MODULE}.response_mapper.map_response",
            return_value=mapped_response
        ):

            with ThreadPoolExecutor(
                max_workers=4
            ) as executor:

                futures = [
                    executor.submit(
                        AnalyticsService().execute,
                        request_data
                    )
                    for _ in range(4)
                ]

                results = [
                    future.result(timeout=5)
                    for future in futures
                ]

    assert max_active_requests == 1

    assert len(results) == 4

    assert all(
        result.status == "success"
        for result in results
    )