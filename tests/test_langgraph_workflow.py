from unittest.mock import patch

import pytest

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)

from workflow.graph_state import create_initial_state

from workflow.compiled_graph import get_compiled_graph

from workflow.graph_service import graph_service


QUESTION = "What are the total orders?"

VALID_SQL = (
    "SELECT COUNT(DISTINCT order_id) "
    "AS total_orders FROM orders"
)

INVALID_SQL = (
    "SELECT COUNT(invalid_column) "
    "AS total_orders FROM orders"
)


# ==========================================
# MOCK AGENTS
# ==========================================

@pytest.fixture
def agents():

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    generation = SQLGenerationResult(
        sql=VALID_SQL,
        explanation="Count orders.",
        tables_used=["orders"]
    )

    validation = SQLValidationResult(
        is_valid=True,
        validated_sql=VALID_SQL
    )

    execution = QueryExecutionResult(
        success=True,
        columns=["total_orders"],
        rows=[{"total_orders": 100000}],
        row_count=1,
        execution_time_seconds=0.01
    )

    explanation = ExplanationResult(
        answer="Total orders: 100,000.",
        chart_type="kpi"
    )

    with (
        patch(
            "workflow.graph_nodes.planner_agent.plan",
            return_value=plan
        ) as planner,

        patch(
            "workflow.graph_nodes.sql_writer_agent.generate",
            return_value=generation
        ) as writer,

        patch(
            "workflow.graph_nodes.sql_validator_agent.validate",
            return_value=validation
        ) as validator,

        patch(
            "workflow.graph_nodes.sql_correction_agent.correct",
            return_value=generation
        ) as correction,

        patch(
            "workflow.graph_nodes.sql_executor_agent.execute",
            return_value=execution
        ) as executor,

        patch(
            "workflow.graph_nodes.explainer_agent.explain",
            return_value=explanation
        ) as explainer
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
# HELPER: EXECUTE ACTUAL GRAPH
# ==========================================

def invoke_graph(max_retries=2):

    state = create_initial_state(
        question=QUESTION,
        max_sql_retries=max_retries
    )

    graph = get_compiled_graph()

    return graph.invoke(
        state,
        config={
            "recursion_limit": 25
        }
    )


# ==========================================
# 1. SUCCESSFUL NODE EXECUTION ORDER
# ==========================================

def test_successful_node_order(agents):

    result = invoke_graph()

    assert result["status"] == "success"

    assert result["visited_nodes"] == [
        "planner",
        "sql_writer",
        "sql_validator",
        "sql_executor",
        "explainer"
    ]


# ==========================================
# 2. MAXIMUM RETRY BOUNDARY
# ==========================================

@pytest.mark.parametrize(
    "max_retries",
    [0, 1, 2, 3]
)
def test_retry_boundary(
    agents,
    max_retries
):

    agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=False,
            errors=["Unknown SQL column."]
        )
    )

    result = invoke_graph(max_retries)

    assert result["status"] == "validation_failed"

    assert result["sql_retry_count"] == max_retries

    assert agents["correction"].call_count == (
        max_retries
    )

    assert agents["validator"].call_count == (
        max_retries + 1
    )

    agents["executor"].assert_not_called()

    agents["explainer"].assert_not_called()


# ==========================================
# 3. SECURITY FAILURE NEVER EXECUTES
# ==========================================

@pytest.mark.parametrize(
    "error",
    [
        "Security validation failed.",
        "Blocked SQL function: SLEEP.",
        "Forbidden SQL statement.",
        "Multiple SQL statements detected.",
        "Unsafe SQL detected."
    ]
)
def test_security_failure(
    agents,
    error
):

    agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=False,
            errors=[error]
        )
    )

    result = invoke_graph()

    assert result["status"] == "validation_failed"

    assert result["sql_retry_count"] == 0

    assert result["visited_nodes"] == [
        "planner",
        "sql_writer",
        "sql_validator"
    ]

    agents["correction"].assert_not_called()

    agents["executor"].assert_not_called()


# ==========================================
# 4. CORRECTED SQL MUST BE VALIDATED
# ==========================================

def test_corrected_sql_validation(agents):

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

    result = invoke_graph()

    assert result["status"] == "success"

    assert result["sql_retry_count"] == 1

    assert result["visited_nodes"] == [
        "planner",
        "sql_writer",
        "sql_validator",
        "sql_correction",
        "sql_validator",
        "sql_executor",
        "explainer"
    ]

    second_validation = (
        agents["validator"].call_args_list[1]
    )

    assert (
        second_validation.kwargs[
            "generation_result"
        ].sql
        == VALID_SQL
    )

    executed_validation = (
        agents["executor"].call_args.args[0]
    )

    assert executed_validation.is_valid

    assert executed_validation.validated_sql == (
        VALID_SQL
    )


# ==========================================
# 5. STATE ISOLATION
# ==========================================

def test_request_state_isolation(agents):

    first = invoke_graph()

    second = invoke_graph()

    assert first["request_id"] != (
        second["request_id"]
    )

    assert first["sql_retry_count"] == 0

    assert second["sql_retry_count"] == 0

    first["warnings"].append(
        "First request warning."
    )

    assert "First request warning." not in (
        second["warnings"]
    )


# ==========================================
# 6. RETRY STATE RESET
# ==========================================

def test_retry_state_reset(agents):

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

    first = invoke_graph()

    assert first["status"] == "success"

    assert first["sql_retry_count"] == 1

    agents["validator"].side_effect = None

    second = invoke_graph()

    assert second["status"] == "success"

    assert second["sql_retry_count"] == 0

    assert second["validation_errors"] == []

    assert second["previous_sql"] is None

    assert second["error"] is None


# ==========================================
# 7. TOKEN USAGE TRACKING
# ==========================================

def test_workflow_token_usage(agents):

    before = {
        "total_requests": 10,
        "successful_requests": 10,
        "failed_requests": 0,
        "input_tokens": 5000,
        "output_tokens": 1000,
        "total_tokens": 6000
    }

    after = {
        "total_requests": 12,
        "successful_requests": 12,
        "failed_requests": 0,
        "input_tokens": 7500,
        "output_tokens": 1500,
        "total_tokens": 9000
    }

    with patch(
        "workflow.graph_service."
        "llm_service.get_usage_summary",
        side_effect=[before, after]
    ):

        response = graph_service.run(QUESTION)

    assert response.status == "success"

    assert response.usage.total_requests == 2

    assert response.usage.successful_requests == 2

    assert response.usage.failed_requests == 0

    assert response.usage.input_tokens == 2500

    assert response.usage.output_tokens == 500

    assert response.usage.total_tokens == 3000


# ==========================================
# 8. VALIDATION WARNING PROPAGATION
# ==========================================

def test_validation_warning_propagation(agents):

    agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=True,
            validated_sql=VALID_SQL,
            warnings=[
                "Full table scan detected."
            ]
        )
    )

    result = invoke_graph()

    assert result["status"] == "success"

    assert "Full table scan detected." in (
        result["warnings"]
    )


# ==========================================
# 9. UNSUPPORTED REQUEST TERMINATION
# ==========================================

def test_unsupported_termination(agents):

    agents["planner"].return_value = QueryPlan(
        intent="unsupported"
    )

    result = invoke_graph()

    assert result["status"] == "unsupported"

    assert result["visited_nodes"] == [
        "planner"
    ]

    agents["writer"].assert_not_called()

    agents["validator"].assert_not_called()

    agents["executor"].assert_not_called()

    agents["explainer"].assert_not_called()


# ==========================================
# 10. EXECUTION FAILURE TERMINATION
# ==========================================

def test_execution_failure_termination(agents):

    agents["executor"].return_value = (
        QueryExecutionResult(
            success=False,
            error="QUERY_TIMEOUT: Query timed out."
        )
    )

    result = invoke_graph()

    assert result["status"] == "execution_failed"

    assert result["visited_nodes"] == [
        "planner",
        "sql_writer",
        "sql_validator",
        "sql_executor"
    ]

    agents["explainer"].assert_not_called()