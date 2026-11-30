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
    SQLGenerationError,
    ExplanationError
)

from workflow.graph_state import create_initial_state

from workflow.graph_nodes import (
    planner_node,
    sql_writer_node,
    sql_validator_node,
    sql_executor_node,
    explainer_node
)


QUESTION = "What are the total orders?"

SQL = (
    "SELECT COUNT(DISTINCT order_id) "
    "AS total_orders FROM orders"
)


# ==========================================
# TEST FIXTURES
# ==========================================

@pytest.fixture
def state():

    return create_initial_state(QUESTION)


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
        sql=SQL,
        explanation="Count distinct orders.",
        tables_used=["orders"]
    )


@pytest.fixture
def validation_result():

    return SQLValidationResult(
        is_valid=True,
        validated_sql=SQL
    )


@pytest.fixture
def execution_result():

    return QueryExecutionResult(
        success=True,
        columns=["total_orders"],
        rows=[{"total_orders": 100000}],
        row_count=1,
        execution_time_seconds=0.05
    )


@pytest.fixture
def explanation():

    return ExplanationResult(
        answer="Total Orders is 100,000.",
        chart_type="kpi",
        chart_title="Total Orders",
        y_axis="total_orders"
    )


# ==========================================
# PLANNER NODE TESTS
# ==========================================

def test_planner_success(state, plan):

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        return_value=plan
    ):

        result = planner_node(state)

    assert result["plan"] == plan

    assert result["status"] is None

    assert result["current_stage"] == "planner"

    assert result["visited_nodes"] == ["planner"]


def test_planner_clarification(state):

    plan = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question="Best seller by which metric?"
    )

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        return_value=plan
    ):

        result = planner_node(state)

    assert result["status"] == "clarification"

    assert result["clarification_question"]


def test_planner_unsupported(state):

    plan = QueryPlan(
        intent="unsupported"
    )

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        return_value=plan
    ):

        result = planner_node(state)

    assert result["status"] == "unsupported"


def test_planner_error(state):

    error = PlanningError()

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        side_effect=error
    ):

        result = planner_node(state)

    assert result["status"] == "error"

    assert result["error"].error_code == error.error_code


# ==========================================
# SQL WRITER NODE TESTS
# ==========================================

def test_sql_writer_success(
    state,
    plan,
    generation_result
):

    state["plan"] = plan

    with patch(
        "workflow.graph_nodes.sql_writer_agent.generate",
        return_value=generation_result
    ) as mock:

        result = sql_writer_node(state)

    assert result["generation_result"] == generation_result

    assert result["status"] is None

    assert result["current_stage"] == "sql_writer"

    mock.assert_called_once_with(
        question=QUESTION,
        plan=plan
    )


def test_sql_writer_missing_plan(state):

    with patch(
        "workflow.graph_nodes.sql_writer_agent.generate"
    ) as mock:

        result = sql_writer_node(state)

    assert result["status"] == "error"

    mock.assert_not_called()


def test_sql_writer_error(state, plan):

    state["plan"] = plan

    error = SQLGenerationError()

    with patch(
        "workflow.graph_nodes.sql_writer_agent.generate",
        side_effect=error
    ):

        result = sql_writer_node(state)

    assert result["status"] == "error"

    assert result["error"].error_code == error.error_code


# ==========================================
# SQL VALIDATOR NODE TESTS
# ==========================================

def test_sql_validator_success(
    state,
    plan,
    generation_result,
    validation_result
):

    state["plan"] = plan

    state["generation_result"] = generation_result

    with patch(
        "workflow.graph_nodes.sql_validator_agent.validate",
        return_value=validation_result
    ):

        result = sql_validator_node(state)

    assert result["validation_result"].is_valid

    assert result["status"] is None

    assert result["validation_errors"] == []


def test_sql_validator_failure(
    state,
    plan,
    generation_result
):

    state["plan"] = plan

    state["generation_result"] = generation_result

    invalid_result = SQLValidationResult(
        is_valid=False,
        errors=["Unknown column."]
    )

    with patch(
        "workflow.graph_nodes.sql_validator_agent.validate",
        return_value=invalid_result
    ):

        result = sql_validator_node(state)

    assert result["status"] == "validation_failed"

    assert result["validation_errors"] == [
        "Unknown column."
    ]

    assert result["previous_sql"] == SQL

    assert result["error"].error_code == (
        "SQL_VALIDATION_ERROR"
    )


def test_sql_validator_missing_sql(state, plan):

    state["plan"] = plan

    with patch(
        "workflow.graph_nodes.sql_validator_agent.validate"
    ) as mock:

        result = sql_validator_node(state)

    assert result["status"] == "error"

    mock.assert_not_called()


def test_warning_propagation(
    state,
    plan,
    generation_result
):

    state["plan"] = plan

    state["generation_result"] = generation_result

    state["warnings"] = ["Existing warning."]

    validation = SQLValidationResult(
        is_valid=True,
        validated_sql=SQL,
        warnings=[
            "Existing warning.",
            "Full table scan."
        ]
    )

    with patch(
        "workflow.graph_nodes.sql_validator_agent.validate",
        return_value=validation
    ):

        result = sql_validator_node(state)

    assert result["warnings"] == [
        "Existing warning.",
        "Full table scan."
    ]


# ==========================================
# SQL EXECUTOR NODE TESTS
# ==========================================

def test_sql_executor_success(
    state,
    validation_result,
    execution_result
):

    state["validation_result"] = validation_result

    with patch(
        "workflow.graph_nodes.sql_executor_agent.execute",
        return_value=execution_result
    ):

        result = sql_executor_node(state)

    assert result["execution_result"].success

    assert result["status"] is None


def test_sql_executor_missing_validation(state):

    with patch(
        "workflow.graph_nodes.sql_executor_agent.execute"
    ) as mock:

        result = sql_executor_node(state)

    assert result["status"] == "error"

    mock.assert_not_called()


def test_sql_executor_rejects_invalid_sql(state):

    state["validation_result"] = SQLValidationResult(
        is_valid=False,
        errors=["Unsafe SQL."]
    )

    with patch(
        "workflow.graph_nodes.sql_executor_agent.execute"
    ) as mock:

        result = sql_executor_node(state)

    assert result["status"] == "error"

    mock.assert_not_called()


@pytest.mark.parametrize(
    "raw_error,expected_code",
    [
        (
            "QUERY_TIMEOUT: Timeout.",
            "QUERY_TIMEOUT"
        ),
        (
            "DATABASE_CONNECTION_ERROR: Connection lost.",
            "DATABASE_CONNECTION_ERROR"
        ),
        (
            "QUERY_EXECUTION_ERROR: Failed.",
            "QUERY_EXECUTION_ERROR"
        )
    ]
)
def test_sql_executor_failure(
    state,
    validation_result,
    raw_error,
    expected_code
):

    state["validation_result"] = validation_result

    failed_result = QueryExecutionResult(
        success=False,
        columns=[],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01,
        error=raw_error
    )

    with patch(
        "workflow.graph_nodes.sql_executor_agent.execute",
        return_value=failed_result
    ):

        result = sql_executor_node(state)

    assert result["status"] == "execution_failed"

    assert result["error"].error_code == expected_code


# ==========================================
# EXPLAINER NODE TESTS
# ==========================================

def test_explainer_success(
    state,
    plan,
    execution_result,
    explanation
):

    state["plan"] = plan

    state["execution_result"] = execution_result

    with patch(
        "workflow.graph_nodes.explainer_agent.explain",
        return_value=explanation
    ):

        result = explainer_node(state)

    assert result["status"] == "success"

    assert result["current_stage"] == "completed"

    assert result["explanation"] == explanation


def test_explainer_missing_execution(state, plan):

    state["plan"] = plan

    with patch(
        "workflow.graph_nodes.explainer_agent.explain"
    ) as mock:

        result = explainer_node(state)

    assert result["status"] == "error"

    mock.assert_not_called()


def test_explainer_error(
    state,
    plan,
    execution_result
):

    state["plan"] = plan

    state["execution_result"] = execution_result

    error = ExplanationError()

    with patch(
        "workflow.graph_nodes.explainer_agent.explain",
        side_effect=error
    ):

        result = explainer_node(state)

    assert result["status"] == "error"

    assert result["error"].error_code == error.error_code


# ==========================================
# COMMON NODE TESTS
# ==========================================

def test_performance_tracking(state, plan):

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        return_value=plan
    ):

        result = planner_node(state)

    assert result["performance"].planning_seconds >= 0


def test_performance_accumulation(state, plan):

    state["performance"].planning_seconds = 2.0

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        return_value=plan
    ):

        result = planner_node(state)

    assert result["performance"].planning_seconds >= 2.0


def test_workflow_history(state, plan, generation_result):

    state["plan"] = plan

    state["visited_nodes"] = ["planner"]

    with patch(
        "workflow.graph_nodes.sql_writer_agent.generate",
        return_value=generation_result
    ):

        result = sql_writer_node(state)

    assert result["visited_nodes"] == [
        "planner",
        "sql_writer"
    ]


def test_original_state_not_modified(state, plan):

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        return_value=plan
    ):

        result = planner_node(state)

    assert state["plan"] is None

    assert state["visited_nodes"] == []

    assert state["performance"].planning_seconds == 0

    assert result["plan"] == plan


def test_unexpected_error_sanitization(state):

    with patch(
        "workflow.graph_nodes.planner_agent.plan",
        side_effect=RuntimeError("Secret internal details.")
    ):

        result = planner_node(state)

    assert result["status"] == "error"

    assert result["error"].error_code == "APPLICATION_ERROR"

    assert "Secret" not in result["message"]


# ==========================================
# MANUAL STATE TRANSITION TEST
# ==========================================

def test_complete_node_flow(
    state,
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
        ),
        patch(
            "workflow.graph_nodes.sql_writer_agent.generate",
            return_value=generation_result
        ),
        patch(
            "workflow.graph_nodes.sql_validator_agent.validate",
            return_value=validation_result
        ),
        patch(
            "workflow.graph_nodes.sql_executor_agent.execute",
            return_value=execution_result
        ),
        patch(
            "workflow.graph_nodes.explainer_agent.explain",
            return_value=explanation
        )
    ):

        state.update(planner_node(state))

        state.update(sql_writer_node(state))

        state.update(sql_validator_node(state))

        state.update(sql_executor_node(state))

        state.update(explainer_node(state))

    assert state["status"] == "success"

    assert state["current_stage"] == "completed"

    assert state["execution_result"].rows == [
        {"total_orders": 100000}
    ]

    assert state["visited_nodes"] == [
        "planner",
        "sql_writer",
        "sql_validator",
        "sql_executor",
        "explainer"
    ]