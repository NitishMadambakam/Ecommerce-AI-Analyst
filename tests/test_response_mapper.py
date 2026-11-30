import pytest

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)

from core.pipeline_schemas import (
    PipelineResponse,
    PipelineError,
    PipelinePerformance,
    PipelineUsage
)

from backend.schemas.response import AnalyticsResponse

from backend.services.response_mapper import (
    response_mapper
)


QUESTION = "What are the total orders?"

GENERATED_SQL = (
    "SELECT COUNT(DISTINCT order_id) "
    "AS total_orders FROM orders"
)

VALIDATED_SQL = GENERATED_SQL + " LIMIT 1000"


# ==========================================
# SUCCESSFUL PIPELINE FIXTURE
# ==========================================

@pytest.fixture
def success_response():

    return PipelineResponse(
        question=QUESTION,
        status="success",
        current_stage="completed",
        message="Analytics completed.",
        plan=QueryPlan(
            intent="aggregation",
            metrics=["total_orders"],
            required_tables=["orders"]
        ),
        generation_result=SQLGenerationResult(
            sql=GENERATED_SQL,
            explanation="Count total orders.",
            tables_used=["orders"]
        ),
        validation_result=SQLValidationResult(
            is_valid=True,
            validated_sql=VALIDATED_SQL
        ),
        execution_result=QueryExecutionResult(
            success=True,
            columns=["total_orders"],
            rows=[
                {"total_orders": 100000}
            ],
            row_count=1,
            execution_time_seconds=0.08
        ),
        explanation=ExplanationResult(
            answer="Total orders: 100,000.",
            insights=["100,000 orders recorded."],
            chart_type="kpi",
            chart_title="Total Orders",
            y_axis="total_orders",
            limitations=["Synthetic dataset."]
        ),
        warnings=["Example warning."],
        performance=PipelinePerformance(
            planning_seconds=1.5,
            sql_generation_seconds=1.2,
            sql_validation_seconds=0.05,
            sql_execution_seconds=0.08,
            explanation_seconds=0.01,
            total_seconds=3.0
        ),
        usage=PipelineUsage(
            total_requests=2,
            successful_requests=2,
            input_tokens=5000,
            output_tokens=200,
            total_tokens=5200
        )
    )


# ==========================================
# 1. SUCCESSFUL RESPONSE
# ==========================================

def test_success_response(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert isinstance(result, AnalyticsResponse)

    assert result.status == "success"

    assert result.answer == "Total orders: 100,000."

    assert result.error is None


# ==========================================
# 2. REQUEST INFORMATION
# ==========================================

def test_request_information(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.request_id == (
        success_response.request_id
    )

    assert result.question == QUESTION


# ==========================================
# 3. VALIDATED SQL ONLY
# ==========================================

def test_validated_sql(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.sql == VALIDATED_SQL

    assert result.sql != GENERATED_SQL


# ==========================================
# 4. QUERY DATA
# ==========================================

def test_query_data(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.data.columns == ["total_orders"]

    assert result.data.rows == [
        {"total_orders": 100000}
    ]

    assert result.data.row_count == 1


# ==========================================
# 5. CHART RECOMMENDATION
# ==========================================

def test_chart_recommendation(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.chart.chart_type == "kpi"

    assert result.chart.chart_title == "Total Orders"

    assert result.chart.y_axis == "total_orders"


# ==========================================
# 6. INSIGHTS AND LIMITATIONS
# ==========================================

def test_insights_and_limitations(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.insights == [
        "100,000 orders recorded."
    ]

    assert result.limitations == [
        "Synthetic dataset."
    ]


# ==========================================
# 7. WARNINGS
# ==========================================

def test_warnings(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.warnings == [
        "Example warning."
    ]


# ==========================================
# 8. PERFORMANCE
# ==========================================

def test_performance(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.performance.model_dump() == (
        success_response.performance.model_dump()
    )


# ==========================================
# 9. TOKEN USAGE
# ==========================================

def test_token_usage(success_response):

    result = response_mapper.map_response(
        success_response
    )

    assert result.usage.model_dump() == (
        success_response.usage.model_dump()
    )


# ==========================================
# 10. CLARIFICATION RESPONSE
# ==========================================

def test_clarification_response():

    response = PipelineResponse(
        question="Who is the best seller?",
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

    result = response_mapper.map_response(response)

    assert result.status == "clarification"

    assert result.clarification_question == (
        "Best seller by revenue or units sold?"
    )

    assert result.sql is None

    assert result.data is None

    assert result.chart.chart_type == "none"


# ==========================================
# 11. UNSUPPORTED RESPONSE
# ==========================================

def test_unsupported_response():

    response = PipelineResponse(
        question="Delete all customers",
        status="unsupported",
        current_stage="planner",
        message="Unsupported question.",
        plan=QueryPlan(
            intent="unsupported"
        )
    )

    result = response_mapper.map_response(response)

    assert result.status == "unsupported"

    assert result.sql is None

    assert result.data is None

    assert result.answer is None


# ==========================================
# 12. VALIDATION FAILURE
# ==========================================

def test_validation_failure():

    response = PipelineResponse(
        question=QUESTION,
        status="validation_failed",
        current_stage="sql_validator",
        message="SQL validation failed.",
        generation_result=SQLGenerationResult(
            sql="SELECT invalid_column FROM orders",
            explanation="Invalid SQL.",
            tables_used=["orders"]
        ),
        validation_result=SQLValidationResult(
            is_valid=False,
            errors=["Unknown column."]
        ),
        error=PipelineError(
            error_code="SQL_VALIDATION_ERROR",
            message="SQL validation failed.",
            stage="sql_validator"
        )
    )

    result = response_mapper.map_response(response)

    assert result.status == "validation_failed"

    assert result.sql is None

    assert result.data is None

    assert result.error.error_code == (
        "SQL_VALIDATION_ERROR"
    )


# ==========================================
# 13. EXECUTION FAILURE
# ==========================================

def test_execution_failure():

    response = PipelineResponse(
        question=QUESTION,
        status="execution_failed",
        current_stage="sql_executor",
        message="Query execution failed.",
        execution_result=QueryExecutionResult(
            success=False,
            error="QUERY_TIMEOUT: Query timed out."
        ),
        error=PipelineError(
            error_code="QUERY_TIMEOUT",
            message="Query timed out.",
            stage="sql_executor"
        )
    )

    result = response_mapper.map_response(response)

    assert result.status == "execution_failed"

    assert result.data is None

    assert result.sql is None

    assert result.error.error_code == "QUERY_TIMEOUT"


# ==========================================
# 14. APPLICATION ERROR
# ==========================================

def test_application_error():

    response = PipelineResponse(
        question=QUESTION,
        status="error",
        current_stage="planner",
        message="Service unavailable.",
        error=PipelineError(
            error_code="LLM_SERVICE_UNAVAILABLE",
            message="Service unavailable.",
            stage="planner",
            retryable=True
        )
    )

    result = response_mapper.map_response(response)

    assert result.status == "error"

    assert result.error.retryable is True

    assert result.error.stage == "planner"


# ==========================================
# 15. INVALID INPUT TYPE
# ==========================================

@pytest.mark.parametrize(
    "value",
    [None, {}, "invalid", 123]
)
def test_invalid_input(value):

    with pytest.raises(TypeError):

        response_mapper.map_response(value)


# ==========================================
# 16. RESPONSE ISOLATION
# ==========================================

def test_response_isolation(success_response):

    result = response_mapper.map_response(
        success_response
    )

    result.warnings.append("New warning.")

    result.insights.append("New insight.")

    result.data.rows[0]["total_orders"] = 0

    assert "New warning." not in (
        success_response.warnings
    )

    assert "New insight." not in (
        success_response.explanation.insights
    )

    assert (
        success_response.execution_result
        .rows[0]["total_orders"]
        == 100000
    )


# ==========================================
# 17. INTERNAL FIELDS NOT EXPOSED
# ==========================================

def test_internal_fields_not_exposed(
    success_response
):

    result = response_mapper.map_response(
        success_response
    )

    payload = result.model_dump()

    internal_fields = [
        "plan",
        "generation_result",
        "validation_result",
        "execution_result",
        "explanation",
        "current_stage"
    ]

    for field in internal_fields:

        assert field not in payload


# ==========================================
# 18. JSON SERIALIZATION
# ==========================================

def test_json_serialization(success_response):

    result = response_mapper.map_response(
        success_response
    )

    serialized = result.model_dump_json()

    restored = AnalyticsResponse.model_validate_json(
        serialized
    )

    assert restored == result