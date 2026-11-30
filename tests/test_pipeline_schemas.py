import json

import pytest

from pydantic import ValidationError

from core.pipeline_schemas import (
    PipelineResponse,
    PipelineError,
    PipelinePerformance,
    PipelineUsage
)

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)


# ==========================================
# TEST HELPERS
# ==========================================

def create_success_data():

    sql = "SELECT COUNT(*) AS total_orders FROM orders"

    return {

        "question": "What are the total orders?",

        "status": "success",

        "current_stage": "completed",

        "message": "Total orders is 100,000.",

        "plan": QueryPlan(
            intent="aggregation",
            metrics=["total_orders"],
            required_tables=["orders"]
        ),

        "generation_result": SQLGenerationResult(
            sql=sql,
            explanation="Count all orders.",
            tables_used=["orders"]
        ),

        "validation_result": SQLValidationResult(
            is_valid=True,
            validated_sql=sql
        ),

        "execution_result": QueryExecutionResult(
            success=True,
            columns=["total_orders"],
            rows=[{"total_orders": 100000}],
            row_count=1,
            execution_time_seconds=0.05
        ),

        "explanation": ExplanationResult(
            answer="Total orders is 100,000.",
            chart_type="kpi",
            chart_title="Total Orders",
            y_axis="total_orders"
        )
    }


# ==========================================
# 1. SUCCESSFUL RESPONSE
# ==========================================

def test_successful_response():

    response = PipelineResponse(
        **create_success_data()
    )

    assert response.status == "success"

    assert response.current_stage == "completed"

    assert response.execution_result.row_count == 1

    assert response.explanation.chart_type == "kpi"

    assert response.error is None


# ==========================================
# 2. UNIQUE REQUEST ID
# ==========================================

def test_unique_request_id():

    first = PipelineResponse(
        **create_success_data()
    )

    second = PipelineResponse(
        **create_success_data()
    )

    assert first.request_id != second.request_id


# ==========================================
# 3. DEFAULT PERFORMANCE AND USAGE
# ==========================================

def test_default_performance():

    response = PipelineResponse(
        **create_success_data()
    )

    assert response.performance.total_seconds == 0


def test_default_usage():

    response = PipelineResponse(
        **create_success_data()
    )

    assert response.usage.total_requests == 0

    assert response.usage.total_tokens == 0


# ==========================================
# 4. MISSING SUCCESS FIELDS
# ==========================================

@pytest.mark.parametrize(
    "field",
    [
        "plan",
        "generation_result",
        "validation_result",
        "execution_result",
        "explanation"
    ]
)
def test_missing_success_fields(field):

    data = create_success_data()

    data[field] = None

    with pytest.raises(ValidationError):

        PipelineResponse(**data)


# ==========================================
# 5. CLARIFICATION RESPONSE
# ==========================================

def test_clarification_response():

    response = PipelineResponse(
        question="Who is the best seller?",
        status="clarification",
        current_stage="planner",
        message="Additional information is required.",
        plan=QueryPlan(
            intent="ranking",
            needs_clarification=True,
            clarification_question="Best seller by which metric?"
        ),
        clarification_question="Best seller by which metric?"
    )

    assert response.status == "clarification"

    assert response.clarification_question

    assert response.execution_result is None


def test_missing_clarification_question():

    with pytest.raises(ValidationError):

        PipelineResponse(
            question="Who is the best seller?",
            status="clarification",
            current_stage="planner",
            message="Clarification required."
        )


# ==========================================
# 6. UNSUPPORTED RESPONSE
# ==========================================

def test_unsupported_response():

    response = PipelineResponse(
        question="Delete all customers.",
        status="unsupported",
        current_stage="planner",
        message="Database modifications are not supported.",
        plan=QueryPlan(
            intent="unsupported"
        )
    )

    assert response.status == "unsupported"

    assert response.generation_result is None


# ==========================================
# 7. VALIDATION FAILURE
# ==========================================

def test_validation_failure():

    response = PipelineResponse(
        question="Show total orders.",
        status="validation_failed",
        current_stage="sql_validator",
        message="Generated SQL failed validation.",
        validation_result=SQLValidationResult(
            is_valid=False,
            errors=["Unknown column."]
        ),
        error=PipelineError(
            error_code="SQL_VALIDATION_ERROR",
            message="Generated SQL is invalid.",
            stage="sql_validator",
            retryable=False
        )
    )

    assert response.status == "validation_failed"

    assert not response.validation_result.is_valid


# ==========================================
# 8. EXECUTION FAILURE
# ==========================================

def test_execution_failure():

    response = PipelineResponse(
        question="Show total orders.",
        status="execution_failed",
        current_stage="sql_executor",
        message="Database execution failed.",
        execution_result=QueryExecutionResult(
            success=False,
            columns=[],
            rows=[],
            row_count=0,
            execution_time_seconds=0.01,
            error="Query timed out."
        ),
        error=PipelineError(
            error_code="QUERY_TIMEOUT",
            message="Query timed out.",
            stage="sql_executor"
        )
    )

    assert response.status == "execution_failed"

    assert not response.execution_result.success


# ==========================================
# 9. APPLICATION ERROR
# ==========================================

def test_application_error():

    response = PipelineResponse(
        question="Show total orders.",
        status="error",
        current_stage="planner",
        message="AI service is unavailable.",
        error=PipelineError(
            error_code="LLM_SERVICE_UNAVAILABLE",
            message="AI service is unavailable.",
            stage="planner",
            retryable=True
        )
    )

    assert response.error.retryable


def test_missing_error_details():

    with pytest.raises(ValidationError):

        PipelineResponse(
            question="Show total orders.",
            status="error",
            message="Unexpected error."
        )


# ==========================================
# 10. INVALID SUCCESS RESPONSE
# ==========================================

def test_success_with_error():

    data = create_success_data()

    data["error"] = PipelineError(
        error_code="APPLICATION_ERROR",
        message="Unexpected error.",
        stage="explainer"
    )

    with pytest.raises(ValidationError):

        PipelineResponse(**data)


def test_success_with_incomplete_stage():

    data = create_success_data()

    data["current_stage"] = "planner"

    with pytest.raises(ValidationError):

        PipelineResponse(**data)


# ==========================================
# 11. INVALID STATUS AND STAGE
# ==========================================

def test_invalid_status():

    data = create_success_data()

    data["status"] = "unknown"

    with pytest.raises(ValidationError):

        PipelineResponse(**data)


def test_invalid_stage():

    data = create_success_data()

    data["current_stage"] = "unknown"

    with pytest.raises(ValidationError):

        PipelineResponse(**data)


# ==========================================
# 12. PERFORMANCE VALIDATION
# ==========================================

def test_performance_metrics():

    performance = PipelinePerformance(
        planning_seconds=1.5,
        sql_generation_seconds=2.5,
        sql_validation_seconds=0.1,
        sql_execution_seconds=0.2,
        explanation_seconds=0.1,
        total_seconds=4.4
    )

    assert performance.total_seconds == 4.4


def test_negative_performance():

    with pytest.raises(ValidationError):

        PipelinePerformance(
            total_seconds=-1
        )


# ==========================================
# 13. USAGE VALIDATION
# ==========================================

def test_usage_metrics():

    usage = PipelineUsage(
        total_requests=2,
        successful_requests=2,
        input_tokens=4000,
        output_tokens=500,
        total_tokens=4500
    )

    assert usage.total_tokens == 4500


def test_negative_usage():

    with pytest.raises(ValidationError):

        PipelineUsage(
            total_requests=-1
        )


# ==========================================
# 14. JSON COMPATIBILITY
# ==========================================

def test_json_serialization():

    response = PipelineResponse(
        **create_success_data()
    )

    serialized = response.model_dump(
        mode="json"
    )

    json_string = json.dumps(
        serialized,
        ensure_ascii=False,
        allow_nan=False
    )

    restored = json.loads(json_string)

    assert restored["status"] == "success"

    assert restored["execution_result"]["row_count"] == 1


# ==========================================
# 15. INDEPENDENT DEFAULT VALUES
# ==========================================

def test_independent_warnings():

    first = PipelineResponse(
        **create_success_data()
    )

    second = PipelineResponse(
        **create_success_data()
    )

    first.warnings.append("Test warning.")

    assert second.warnings == []    