from unittest.mock import patch

import pytest

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)

from core.exceptions import (
    PlanningError,
    ExplanationError
)

from core.pipeline_schemas import PipelineResponse

from workflow.graph_service import GraphService

from workflow.compiled_graph import get_compiled_graph


QUESTION = "What are the total orders?"

VALID_SQL = (
    "SELECT COUNT(DISTINCT order_id) "
    "AS total_orders FROM orders"
)

INVALID_SQL = (
    "SELECT COUNT(invalid_column) "
    "AS total_orders FROM orders"
)

CORRECTED_SQL = (
    "SELECT COUNT(order_id) "
    "AS total_orders FROM orders"
)


# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def service():

    return GraphService()


@pytest.fixture
def plan():

    return QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )


@pytest.fixture
def generation_result():

    return SQLGenerationResult(
        sql=VALID_SQL,
        explanation="Count total orders.",
        tables_used=["orders"]
    )


@pytest.fixture
def validation_result():

    return SQLValidationResult(
        is_valid=True,
        validated_sql=VALID_SQL
    )


@pytest.fixture
def execution_result():

    return QueryExecutionResult(
        success=True,
        columns=["total_orders"],
        rows=[
            {"total_orders": 100000}
        ],
        row_count=1,
        execution_time_seconds=0.05
    )


@pytest.fixture
def explanation():

    return ExplanationResult(
        answer="Total orders: 100,000.",
        chart_type="kpi"
    )


# ==========================================
# MOCK ALL AGENTS
# ==========================================

@pytest.fixture
def agents(
    plan,
    generation_result,
    validation_result,
    execution_result,
    explanation
):

    with (
        patch(
            "workflow.graph_nodes.planner_agent.plan",
            return_value=plan
        ) as planner,

        patch(
            "workflow.graph_nodes.sql_writer_agent.generate",
            return_value=generation_result
        ) as writer,

        patch(
            "workflow.graph_nodes.sql_validator_agent.validate",
            return_value=validation_result
        ) as validator,

        patch(
            "workflow.graph_nodes.sql_correction_agent.correct"
        ) as correction,

        patch(
            "workflow.graph_nodes.sql_executor_agent.execute",
            return_value=execution_result
        ) as executor,

        patch(
            "workflow.graph_nodes.explainer_agent.explain",
            return_value=explanation
        ) as explainer,

        patch(
            "workflow.graph_service.llm_service.get_usage_summary",
            return_value={}
        )
    ):

        yield {
            "planner": planner,
            "writer": writer,
            "validator": validator,
            "correction": correction,
            "executor": executor,
            "explainer": explainer
        }


# ==========================================
# 1. SUCCESSFUL END-TO-END WORKFLOW
# ==========================================

def test_successful_workflow(service, agents):

    response = service.run(QUESTION)

    assert isinstance(response, PipelineResponse)

    assert response.status == "success"

    assert response.current_stage == "completed"

    assert response.error is None

    assert response.execution_result.rows == [
        {"total_orders": 100000}
    ]

    assert response.explanation.chart_type == "kpi"

    agents["planner"].assert_called_once()

    agents["writer"].assert_called_once()

    agents["validator"].assert_called_once()

    agents["executor"].assert_called_once()

    agents["explainer"].assert_called_once()

    agents["correction"].assert_not_called()


# ==========================================
# 2. CLARIFICATION WORKFLOW
# ==========================================

def test_clarification_workflow(service, agents):

    agents["planner"].return_value = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question=(
            "Best seller by revenue or units sold?"
        )
    )

    response = service.run(
        "Who is the best seller?"
    )

    assert response.status == "clarification"

    assert response.clarification_question == (
        "Best seller by revenue or units sold?"
    )

    assert response.execution_result is None

    agents["writer"].assert_not_called()

    agents["validator"].assert_not_called()

    agents["executor"].assert_not_called()

    agents["explainer"].assert_not_called()


# ==========================================
# 3. UNSUPPORTED QUESTION
# ==========================================

def test_unsupported_workflow(service, agents):

    agents["planner"].return_value = QueryPlan(
        intent="unsupported"
    )

    response = service.run(
        "Delete all customers."
    )

    assert response.status == "unsupported"

    assert response.execution_result is None

    agents["writer"].assert_not_called()

    agents["validator"].assert_not_called()

    agents["executor"].assert_not_called()


# ==========================================
# 4. SUCCESSFUL SQL CORRECTION
# ==========================================

def test_successful_sql_correction(
    service,
    agents
):

    agents["writer"].return_value = (
        SQLGenerationResult(
            sql=INVALID_SQL,
            explanation="Initial SQL.",
            tables_used=["orders"]
        )
    )

    agents["validator"].side_effect = [
        SQLValidationResult(
            is_valid=False,
            errors=["Unknown SQL column."]
        ),
        SQLValidationResult(
            is_valid=True,
            validated_sql=VALID_SQL
        )
    ]

    agents["correction"].return_value = (
        SQLGenerationResult(
            sql=VALID_SQL,
            explanation="Corrected SQL.",
            tables_used=["orders"]
        )
    )

    response = service.run(QUESTION)

    assert response.status == "success"

    assert agents["validator"].call_count == 2

    agents["correction"].assert_called_once()

    agents["executor"].assert_called_once()

    assert response.generation_result.sql == VALID_SQL

    assert response.validation_result.is_valid

    executed_validation = (
        agents["executor"].call_args.args[0]
    )

    assert executed_validation.validated_sql == (
        VALID_SQL
    )


# ==========================================
# 5. RETRY LIMIT EXHAUSTED
# ==========================================

def test_retry_limit_exhausted(
    service,
    agents
):

    agents["writer"].return_value = (
        SQLGenerationResult(
            sql=INVALID_SQL,
            explanation="Invalid SQL.",
            tables_used=["orders"]
        )
    )

    agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=False,
            errors=["Unknown SQL column."]
        )
    )

    agents["correction"].side_effect = [
        SQLGenerationResult(
            sql=CORRECTED_SQL,
            explanation="First correction.",
            tables_used=["orders"]
        ),
        SQLGenerationResult(
            sql=VALID_SQL,
            explanation="Second correction.",
            tables_used=["orders"]
        )
    ]

    response = service.run(
        QUESTION,
        max_sql_retries=2
    )

    assert response.status == "validation_failed"

    assert agents["validator"].call_count == 3

    assert agents["correction"].call_count == 2

    assert response.error is not None

    assert response.execution_result is None

    agents["executor"].assert_not_called()

    agents["explainer"].assert_not_called()


# ==========================================
# 6. SECURITY VIOLATION
# ==========================================

def test_security_violation(service, agents):

    agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=False,
            errors=["Security validation failed."]
        )
    )

    response = service.run(QUESTION)

    assert response.status == "validation_failed"

    assert response.error is not None

    agents["validator"].assert_called_once()

    agents["correction"].assert_not_called()

    agents["executor"].assert_not_called()

    agents["explainer"].assert_not_called()


# ==========================================
# 7. DATABASE EXECUTION FAILURE
# ==========================================

def test_execution_failure(service, agents):

    agents["executor"].return_value = (
        QueryExecutionResult(
            success=False,
            error="QUERY_TIMEOUT: Query timed out."
        )
    )

    response = service.run(QUESTION)

    assert response.status == "execution_failed"

    assert response.current_stage == "sql_executor"

    assert response.error.error_code == (
        "QUERY_TIMEOUT"
    )

    assert not response.execution_result.success

    agents["explainer"].assert_not_called()


# ==========================================
# 8. PLANNER FAILURE
# ==========================================

def test_planner_failure(service, agents):

    agents["planner"].side_effect = (
        PlanningError()
    )

    response = service.run(QUESTION)

    assert response.status == "error"

    assert response.current_stage == "planner"

    assert response.error is not None

    agents["writer"].assert_not_called()

    agents["executor"].assert_not_called()


# ==========================================
# 9. EXPLAINER FAILURE
# ==========================================

def test_explainer_failure(service, agents):

    agents["explainer"].side_effect = (
        ExplanationError()
    )

    response = service.run(QUESTION)

    assert response.status == "error"

    assert response.current_stage == "explainer"

    assert response.error is not None

    assert response.execution_result.success

    agents["executor"].assert_called_once()

    agents["explainer"].assert_called_once()


# ==========================================
# 10. RETRIES DISABLED
# ==========================================

def test_retries_disabled(service, agents):

    agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=False,
            errors=["Unknown SQL column."]
        )
    )

    response = service.run(
        QUESTION,
        max_sql_retries=0
    )

    assert response.status == "validation_failed"

    agents["validator"].assert_called_once()

    agents["correction"].assert_not_called()

    agents["executor"].assert_not_called()


# ==========================================
# 11. INDEPENDENT WORKFLOW REQUESTS
# ==========================================

def test_independent_requests(service, agents):

    first = service.run(QUESTION)

    second = service.run(QUESTION)

    assert first.status == "success"

    assert second.status == "success"

    assert first.request_id != second.request_id

    assert agents["planner"].call_count == 2

    assert agents["executor"].call_count == 2


# ==========================================
# 12. GRAPH CACHE REUSE
# ==========================================

def test_graph_cache_reuse(service, agents):

    first_graph = get_compiled_graph()

    response = service.run(QUESTION)

    second_graph = get_compiled_graph()

    assert response.status == "success"

    assert first_graph is second_graph


# ==========================================
# 13. RESPONSE SERIALIZATION
# ==========================================

def test_response_serialization(service, agents):

    response = service.run(QUESTION)

    serialized = response.model_dump_json()

    restored = PipelineResponse.model_validate_json(
        serialized
    )

    assert restored.status == "success"

    assert restored.request_id == response.request_id

    assert restored.execution_result.rows == [
        {"total_orders": 100000}
    ]


# ==========================================
# 14. PERFORMANCE TRACKING
# ==========================================

def test_performance_tracking(service, agents):

    response = service.run(QUESTION)

    performance = response.performance

    assert response.status == "success"

    assert performance.total_seconds > 0

    assert performance.planning_seconds >= 0

    assert performance.sql_generation_seconds >= 0

    assert performance.sql_validation_seconds >= 0

    assert performance.sql_execution_seconds >= 0

    assert performance.explanation_seconds >= 0