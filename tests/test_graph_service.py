from datetime import date
from time import perf_counter
from unittest.mock import patch

import pytest

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)

from core.pipeline_schemas import PipelineResponse

from core.exceptions import SQLGenerationError

from workflow.graph_state import create_initial_state

from workflow.graph_service import GraphService


QUESTION = "What are the total orders?"

SQL = (
    "SELECT COUNT(DISTINCT order_id) "
    "AS total_orders FROM orders"
)


# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def service():

    return GraphService()


@pytest.fixture
def state():

    return create_initial_state(
        question=QUESTION
    )


@pytest.fixture
def success_state(state):

    state["status"] = "success"

    state["current_stage"] = "completed"

    state["message"] = "Total orders: 100,000."

    state["plan"] = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    state["generation_result"] = SQLGenerationResult(
        sql=SQL,
        explanation="Count distinct orders.",
        tables_used=["orders"]
    )

    state["validation_result"] = SQLValidationResult(
        is_valid=True,
        validated_sql=SQL
    )

    state["execution_result"] = QueryExecutionResult(
        success=True,
        columns=["total_orders"],
        rows=[
            {"total_orders": 100000}
        ],
        row_count=1,
        execution_time_seconds=0.05
    )

    state["explanation"] = ExplanationResult(
        answer="Total orders: 100,000.",
        chart_type="kpi"
    )

    return state


# ==========================================
# 1. TOKEN USAGE CALCULATION
# ==========================================

def test_calculate_usage(service):

    usage_before = {
        "total_requests": 5,
        "successful_requests": 4,
        "failed_requests": 1,
        "input_tokens": 1000,
        "output_tokens": 200,
        "total_tokens": 1200
    }

    usage_after = {
        "total_requests": 8,
        "successful_requests": 7,
        "failed_requests": 1,
        "input_tokens": 1600,
        "output_tokens": 350,
        "total_tokens": 1950
    }

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value=usage_after
    ):

        usage = service.calculate_usage(
            usage_before
        )

    assert usage.total_requests == 3

    assert usage.successful_requests == 3

    assert usage.failed_requests == 0

    assert usage.input_tokens == 600

    assert usage.output_tokens == 150

    assert usage.total_tokens == 750


def test_zero_token_usage(service):

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        usage = service.calculate_usage({})

    assert usage.total_requests == 0

    assert usage.total_tokens == 0


def test_negative_usage_prevention(service):

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={
            "total_requests": 2,
            "total_tokens": 100
        }
    ):

        usage = service.calculate_usage(
            {
                "total_requests": 5,
                "total_tokens": 500
            }
        )

    assert usage.total_requests == 0

    assert usage.total_tokens == 0


# ==========================================
# 2. SUCCESS RESPONSE
# ==========================================

def test_build_success_response(
    service,
    success_state
):

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=success_state,
            start_time=perf_counter()
        )

    assert isinstance(
        response,
        PipelineResponse
    )

    assert response.status == "success"

    assert response.current_stage == "completed"

    assert response.question == QUESTION

    assert response.error is None

    assert response.execution_result.success

    assert response.execution_result.rows == [
        {"total_orders": 100000}
    ]

    assert response.explanation.chart_type == "kpi"


# ==========================================
# 3. REQUEST ID PRESERVATION
# ==========================================

def test_request_id_preserved(
    service,
    success_state
):

    request_id = success_state["request_id"]

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=success_state,
            start_time=perf_counter()
        )

    assert response.request_id == request_id


# ==========================================
# 4. PERFORMANCE TRACKING
# ==========================================

def test_performance_tracking(
    service,
    success_state
):

    success_state["performance"].planning_seconds = 1.5

    success_state["performance"].sql_generation_seconds = 2.0

    success_state["performance"].sql_validation_seconds = 0.2

    success_state["performance"].sql_execution_seconds = 0.1

    success_state["performance"].explanation_seconds = 0.3

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=success_state,
            start_time=perf_counter() - 5
        )

    assert response.performance.planning_seconds == 1.5

    assert response.performance.sql_generation_seconds == 2.0

    assert response.performance.sql_validation_seconds == 0.2

    assert response.performance.sql_execution_seconds == 0.1

    assert response.performance.explanation_seconds == 0.3

    assert response.performance.total_seconds >= 5


def test_original_performance_not_modified(
    service,
    success_state
):

    original = (
        success_state["performance"]
        .model_dump()
    )

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        service.build_response(
            state=success_state,
            start_time=perf_counter() - 1
        )

    assert (
        success_state["performance"].model_dump()
        == original
    )


# ==========================================
# 5. WARNING PROPAGATION
# ==========================================

def test_warning_propagation(
    service,
    success_state
):

    success_state["warnings"] = [
        "Full table scan detected.",
        "Temporary table detected."
    ]

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=success_state,
            start_time=perf_counter()
        )

    assert response.warnings == [
        "Full table scan detected.",
        "Temporary table detected."
    ]


# ==========================================
# 6. CLARIFICATION RESPONSE
# ==========================================

def test_clarification_response(
    service,
    state
):

    state["status"] = "clarification"

    state["current_stage"] = "planner"

    state["message"] = "Clarification required."

    state["clarification_question"] = (
        "Best seller by revenue or units sold?"
    )

    state["plan"] = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question=(
            state["clarification_question"]
        )
    )

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=state,
            start_time=perf_counter()
        )

    assert response.status == "clarification"

    assert response.clarification_question == (
        "Best seller by revenue or units sold?"
    )

    assert response.execution_result is None

    assert response.error is None


# ==========================================
# 7. UNSUPPORTED RESPONSE
# ==========================================

def test_unsupported_response(
    service,
    state
):

    state["status"] = "unsupported"

    state["current_stage"] = "planner"

    state["message"] = "Unsupported question."

    state["plan"] = QueryPlan(
        intent="unsupported"
    )

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=state,
            start_time=perf_counter()
        )

    assert response.status == "unsupported"

    assert response.generation_result is None

    assert response.execution_result is None


# ==========================================
# 8. UNEXPECTED TERMINATION
# ==========================================

def test_unexpected_termination(
    service,
    state
):

    state["status"] = None

    state["current_stage"] = "sql_validator"

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=state,
            start_time=perf_counter()
        )

    assert response.status == "error"

    assert response.error is not None

    assert response.error.error_code == (
        "APPLICATION_ERROR"
    )

    assert response.current_stage == "sql_validator"


# ==========================================
# 9. INVALID QUESTION INPUT
# ==========================================

@pytest.mark.parametrize(
    "question",
    [
        None,
        "",
        "   ",
        123,
        [],
        {},
        "a" * 2001
    ]
)
def test_invalid_question(
    service,
    question
):

    with patch(
        "workflow.graph_service.get_compiled_graph"
    ) as graph:

        response = service.run(question)

    assert response.status == "error"

    assert response.current_stage == "input"

    assert response.error.error_code == "INVALID_INPUT"

    assert response.usage.total_requests == 0

    assert response.usage.total_tokens == 0

    graph.assert_not_called()


# ==========================================
# 10. INVALID RETRY CONFIGURATION
# ==========================================

@pytest.mark.parametrize(
    "max_retries",
    [
        -1,
        4,
        True,
        "2",
        None
    ]
)
def test_invalid_retry_configuration(
    service,
    max_retries
):

    with patch(
        "workflow.graph_service.get_compiled_graph"
    ) as graph:

        response = service.run(
            question=QUESTION,
            max_sql_retries=max_retries
        )

    assert response.status == "error"

    assert response.error.error_code == "INVALID_INPUT"

    graph.assert_not_called()


# ==========================================
# 11. INVALID REFERENCE DATE
# ==========================================

def test_invalid_reference_date(service):

    with patch(
        "workflow.graph_service.get_compiled_graph"
    ) as graph:

        response = service.run(
            question=QUESTION,
            reference_date="2026-11-28"
        )

    assert response.status == "error"

    assert response.error.error_code == "INVALID_INPUT"

    graph.assert_not_called()


# ==========================================
# 12. APPLICATION ERROR
# ==========================================

def test_application_error(service):

    with (
        patch(
            "workflow.graph_service."
            "llm_service.get_usage_summary",
            return_value={}
        ),

        patch(
            "workflow.graph_service.get_compiled_graph",
            side_effect=SQLGenerationError()
        )
    ):

        response = service.run(QUESTION)

    assert response.status == "error"

    assert response.error is not None

    assert response.error.error_code == (
        "SQL_GENERATION_ERROR"
    )


# ==========================================
# 13. UNEXPECTED APPLICATION ERROR
# ==========================================

def test_unexpected_application_error(service):

    with (
        patch(
            "workflow.graph_service."
            "llm_service.get_usage_summary",
            return_value={}
        ),

        patch(
            "workflow.graph_service.get_compiled_graph",
            side_effect=RuntimeError(
                "Internal confidential information"
            )
        )
    ):

        response = service.run(QUESTION)

    assert response.status == "error"

    assert response.error.error_code == (
        "APPLICATION_ERROR"
    )

    assert "confidential" not in response.message

    assert "confidential" not in response.error.message


# ==========================================
# 14. JSON SERIALIZATION
# ==========================================

def test_response_json_serialization(
    service,
    success_state
):

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        return_value={}
    ):

        response = service.build_response(
            state=success_state,
            start_time=perf_counter()
        )

    json_response = response.model_dump_json()

    restored = PipelineResponse.model_validate_json(
        json_response
    )

    assert restored.status == "success"

    assert restored.request_id == response.request_id

    assert restored.execution_result.rows == [
        {"total_orders": 100000}
    ]