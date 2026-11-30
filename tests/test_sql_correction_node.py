from unittest.mock import patch

import pytest

from langgraph.graph import END

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult
)

from core.exceptions import (
    SQLGenerationError,
    RateLimitExceededError
)

from workflow.graph_state import create_initial_state

from workflow.graph_nodes import sql_correction_node

from workflow.graph_routes import (
    route_after_sql_validator,
    route_after_sql_correction
)


QUESTION = "What are the total orders?"

PREVIOUS_SQL = (
    "SELECT COUNT(invalid_column) "
    "AS total_orders FROM orders"
)

CORRECTED_SQL = (
    "SELECT COUNT(DISTINCT order_id) "
    "AS total_orders FROM orders"
)

ERRORS = [
    "Unknown column: invalid_column"
]


# ==========================================
# TEST FIXTURES
# ==========================================

@pytest.fixture
def state():

    state = create_initial_state(QUESTION)

    state["plan"] = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    state["generation_result"] = SQLGenerationResult(
        sql=PREVIOUS_SQL,
        explanation="Initial SQL.",
        tables_used=["orders"]
    )

    state["validation_result"] = SQLValidationResult(
        is_valid=False,
        errors=ERRORS.copy()
    )

    state["status"] = "validation_failed"

    state["current_stage"] = "sql_validator"

    state["previous_sql"] = PREVIOUS_SQL

    state["validation_errors"] = ERRORS.copy()

    state["visited_nodes"] = [
        "planner",
        "sql_writer",
        "sql_validator"
    ]

    return state


@pytest.fixture
def corrected_result():

    return SQLGenerationResult(
        sql=CORRECTED_SQL,
        explanation="Corrected invalid column.",
        tables_used=["orders"]
    )


# ==========================================
# SUCCESSFUL SQL CORRECTION
# ==========================================

def test_successful_correction(
    state,
    corrected_result
):

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ):

        result = sql_correction_node(state)

    assert result["generation_result"] == corrected_result

    assert result["status"] is None

    assert result["error"] is None

    assert result["sql_retry_count"] == 1


def test_correction_agent_arguments(
    state,
    corrected_result
):

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ) as mock:

        sql_correction_node(state)

    mock.assert_called_once_with(
        question=QUESTION,
        plan=state["plan"],
        previous_sql=PREVIOUS_SQL,
        validation_errors=ERRORS,
        retry_count=0,
        max_retries=2
    )


# ==========================================
# RETRY COUNTER
# ==========================================

def test_second_correction_attempt(
    state,
    corrected_result
):

    state["sql_retry_count"] = 1

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ):

        result = sql_correction_node(state)

    assert result["sql_retry_count"] == 2


def test_retry_limit_reached(state):

    state["sql_retry_count"] = 2

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct"
    ) as mock:

        result = sql_correction_node(state)

    assert result["status"] == "validation_failed"

    mock.assert_not_called()


def test_retries_disabled(state):

    state["max_sql_retries"] = 0

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct"
    ) as mock:

        result = sql_correction_node(state)

    assert result["status"] == "validation_failed"

    mock.assert_not_called()


# ==========================================
# VALIDATION STATE RESET
# ==========================================

def test_validation_state_reset(
    state,
    corrected_result
):

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ):

        result = sql_correction_node(state)

    assert result["validation_result"] is None

    assert result["validation_errors"] == []

    assert result["execution_result"] is None

    assert result["explanation"] is None


# ==========================================
# SECURITY FAILURE
# ==========================================

def test_security_failure_not_corrected(state):

    state["validation_errors"] = [
        "Security validation failed."
    ]

    state["validation_result"] = SQLValidationResult(
        is_valid=False,
        errors=state["validation_errors"]
    )

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct"
    ) as mock:

        result = sql_correction_node(state)

    assert result["status"] == "validation_failed"

    mock.assert_not_called()


# ==========================================
# INVALID WORKFLOW STATE
# ==========================================

@pytest.mark.parametrize(
    "field,value",
    [
        ("plan", None),
        ("previous_sql", None),
        ("validation_result", None),
        ("status", None),
        ("status", "success")
    ]
)
def test_invalid_workflow_state(
    state,
    field,
    value
):

    state[field] = value

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct"
    ) as mock:

        result = sql_correction_node(state)

    assert result["status"] == "error"

    mock.assert_not_called()


# ==========================================
# ERROR HANDLING
# ==========================================

def test_correction_agent_failure(state):

    error = SQLGenerationError()

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        side_effect=error
    ):

        result = sql_correction_node(state)

    assert result["status"] == "error"

    assert result["error"].error_code == error.error_code

    assert result["sql_retry_count"] == 1


def test_rate_limit_failure(state):

    error = RateLimitExceededError()

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        side_effect=error
    ):

        result = sql_correction_node(state)

    assert result["status"] == "error"

    assert result["error"].error_code == error.error_code

    assert result["sql_retry_count"] == 1


# ==========================================
# PERFORMANCE AND HISTORY
# ==========================================

def test_performance_accumulation(
    state,
    corrected_result
):

    state["performance"].sql_generation_seconds = 2.0

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ):

        result = sql_correction_node(state)

    assert (
        result["performance"].sql_generation_seconds
        >= 2.0
    )


def test_workflow_history(
    state,
    corrected_result
):

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ):

        result = sql_correction_node(state)

    assert result["visited_nodes"] == [
        "planner",
        "sql_writer",
        "sql_validator",
        "sql_correction"
    ]


def test_original_state_not_modified(
    state,
    corrected_result
):

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ):

        sql_correction_node(state)

    assert state["sql_retry_count"] == 0

    assert state["status"] == "validation_failed"

    assert state["generation_result"].sql == PREVIOUS_SQL


# ==========================================
# ROUTING INTEGRATION
# ==========================================

def test_correctable_error_routing(state):

    assert (
        route_after_sql_validator(state)
        == "sql_correction"
    )


@pytest.mark.parametrize(
    "error",
    [
        "Security validation failed.",
        "Blocked SQL function.",
        "Database connection failed.",
        "Unexpected validation failure.",
        "Unrecognized error."
    ]
)
def test_non_correctable_error_routing(
    state,
    error
):

    state["validation_result"] = SQLValidationResult(
        is_valid=False,
        errors=[error]
    )

    state["validation_errors"] = [error]

    assert route_after_sql_validator(state) == END


def test_correction_returns_to_validator(
    state,
    corrected_result
):

    with patch(
        "workflow.graph_nodes.sql_correction_agent.correct",
        return_value=corrected_result
    ):

        state.update(
            sql_correction_node(state)
        )

    assert (
        route_after_sql_correction(state)
        == "sql_validator"
    )

    assert state["validation_result"] is None