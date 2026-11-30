from unittest.mock import patch

import pytest

from langgraph.graph import END

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult
)

from core.exceptions import SQLGenerationError

from workflow.graph_state import create_initial_state

from workflow.graph_nodes import (
    sql_validator_node,
    sql_correction_node
)

from workflow.graph_routes import (
    route_after_sql_validator,
    route_after_sql_correction
)


QUESTION = "What are the total orders?"

INITIAL_SQL = (
    "SELECT COUNT(invalid_column) "
    "AS total_orders FROM orders"
)

FIRST_CORRECTION = (
    "SELECT COUNT(wrong_column) "
    "AS total_orders FROM orders"
)

SECOND_CORRECTION = (
    "SELECT COUNT(DISTINCT order_id) "
    "AS total_orders FROM orders"
)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def create_generation_result(sql):

    return SQLGenerationResult(
        sql=sql,
        explanation="Generated SQL.",
        tables_used=["orders"]
    )


def create_invalid_result(
    error="Unknown column."
):

    return SQLValidationResult(
        is_valid=False,
        errors=[error]
    )


def create_valid_result(sql):

    return SQLValidationResult(
        is_valid=True,
        validated_sql=sql
    )


# ==========================================
# TEST FIXTURE
# ==========================================

@pytest.fixture
def state():

    state = create_initial_state(
        question=QUESTION,
        max_sql_retries=2
    )

    state["plan"] = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    state["generation_result"] = (
        create_generation_result(INITIAL_SQL)
    )

    state["visited_nodes"] = [
        "planner",
        "sql_writer"
    ]

    return state


# ==========================================
# SIMULATE RETRY WORKFLOW
# ==========================================

def run_retry_workflow(state):

    # Maximum possible validation attempts:
    # 1 initial attempt + configured corrections.

    max_iterations = (
        state["max_sql_retries"] + 1
    )

    for _ in range(max_iterations):

        # Validate current SQL.

        state.update(
            sql_validator_node(state)
        )

        route = route_after_sql_validator(state)

        # SQL is valid or workflow must terminate.

        if route != "sql_correction":

            return route, state

        # Correct rejected SQL.

        state.update(
            sql_correction_node(state)
        )

        route = route_after_sql_correction(state)

        if route == END:

            return END, state

        assert route == "sql_validator"

    raise AssertionError(
        "Workflow exceeded its retry boundary."
    )


# ==========================================
# 1. VALID SQL WITHOUT CORRECTION
# ==========================================

def test_valid_sql_without_correction(state):

    state["generation_result"] = (
        create_generation_result(
            SECOND_CORRECTION
        )
    )

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            return_value=create_valid_result(
                SECOND_CORRECTION
            )
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct"
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == "sql_executor"

    assert result["sql_retry_count"] == 0

    assert validator.call_count == 1

    correction.assert_not_called()


# ==========================================
# 2. FIRST CORRECTION SUCCEEDS
# ==========================================

def test_first_correction_success(state):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            side_effect=[
                create_invalid_result(),
                create_valid_result(
                    SECOND_CORRECTION
                )
            ]
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct",
            return_value=create_generation_result(
                SECOND_CORRECTION
            )
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == "sql_executor"

    assert result["sql_retry_count"] == 1

    assert validator.call_count == 2

    assert correction.call_count == 1

    assert result["validation_result"].is_valid

    assert result["generation_result"].sql == (
        SECOND_CORRECTION
    )


# ==========================================
# 3. SECOND CORRECTION SUCCEEDS
# ==========================================

def test_second_correction_success(state):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            side_effect=[
                create_invalid_result(),
                create_invalid_result(
                    "Unknown column: wrong_column"
                ),
                create_valid_result(
                    SECOND_CORRECTION
                )
            ]
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct",
            side_effect=[
                create_generation_result(
                    FIRST_CORRECTION
                ),
                create_generation_result(
                    SECOND_CORRECTION
                )
            ]
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == "sql_executor"

    assert result["sql_retry_count"] == 2

    assert validator.call_count == 3

    assert correction.call_count == 2

    assert result["validation_result"].is_valid

    # Verify the second correction receives
    # the latest rejected SQL.

    second_call = correction.call_args_list[1]

    assert second_call.kwargs["previous_sql"] == (
        FIRST_CORRECTION
    )

    assert second_call.kwargs["retry_count"] == 1

    assert second_call.kwargs["validation_errors"] == [
        "Unknown column: wrong_column"
    ]


# ==========================================
# 4. RETRY LIMIT EXHAUSTED
# ==========================================

def test_retry_limit_exhausted(state):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            side_effect=[
                create_invalid_result(),
                create_invalid_result(),
                create_invalid_result()
            ]
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct",
            side_effect=[
                create_generation_result(
                    FIRST_CORRECTION
                ),
                create_generation_result(
                    SECOND_CORRECTION
                )
            ]
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == END

    assert result["status"] == "validation_failed"

    assert result["sql_retry_count"] == 2

    assert validator.call_count == 3

    assert correction.call_count == 2

    assert not result["validation_result"].is_valid


# ==========================================
# 5. SECURITY FAILURE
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
def test_security_failure_stops_workflow(
    state,
    error
):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            return_value=create_invalid_result(
                error
            )
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct"
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == END

    assert result["status"] == "validation_failed"

    assert result["sql_retry_count"] == 0

    assert validator.call_count == 1

    correction.assert_not_called()


# ==========================================
# 6. RETRIES DISABLED
# ==========================================

def test_retries_disabled(state):

    state["max_sql_retries"] = 0

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            return_value=create_invalid_result()
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct"
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == END

    assert result["status"] == "validation_failed"

    assert result["sql_retry_count"] == 0

    assert validator.call_count == 1

    correction.assert_not_called()


# ==========================================
# 7. CORRECTION AGENT FAILURE
# ==========================================

def test_correction_agent_failure(state):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            return_value=create_invalid_result()
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct",
            side_effect=SQLGenerationError()
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == END

    assert result["status"] == "error"

    assert result["sql_retry_count"] == 1

    assert result["error"] is not None

    assert validator.call_count == 1

    assert correction.call_count == 1


# ==========================================
# 8. SECURITY FAILURE AFTER CORRECTION
# ==========================================

def test_security_failure_after_correction(state):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            side_effect=[
                create_invalid_result(),
                create_invalid_result(
                    "Security validation failed."
                )
            ]
        ) as validator,

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct",
            return_value=create_generation_result(
                FIRST_CORRECTION
            )
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == END

    assert result["status"] == "validation_failed"

    assert result["sql_retry_count"] == 1

    assert validator.call_count == 2

    assert correction.call_count == 1


# ==========================================
# 9. WORKFLOW HISTORY
# ==========================================

def test_retry_workflow_history(state):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            side_effect=[
                create_invalid_result(),
                create_invalid_result(),
                create_valid_result(
                    SECOND_CORRECTION
                )
            ]
        ),

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct",
            side_effect=[
                create_generation_result(
                    FIRST_CORRECTION
                ),
                create_generation_result(
                    SECOND_CORRECTION
                )
            ]
        )
    ):

        route, result = run_retry_workflow(state)

    assert route == "sql_executor"

    assert result["visited_nodes"] == [
        "planner",
        "sql_writer",
        "sql_validator",
        "sql_correction",
        "sql_validator",
        "sql_correction",
        "sql_validator"
    ]


# ==========================================
# 10. UNKNOWN VALIDATION FAILURE
# ==========================================

def test_unknown_failure_stops_workflow(state):

    with (
        patch(
            "workflow.graph_nodes."
            "sql_validator_agent.validate",
            return_value=create_invalid_result(
                "Unrecognized validation failure."
            )
        ),

        patch(
            "workflow.graph_nodes."
            "sql_correction_agent.correct"
        ) as correction
    ):

        route, result = run_retry_workflow(state)

    assert route == END

    assert result["status"] == "validation_failed"

    assert result["sql_retry_count"] == 0

    correction.assert_not_called()