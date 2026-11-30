import pytest

from langgraph.graph import END

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult
)

from workflow.graph_state import create_initial_state

from workflow.graph_routes import (
    route_after_planner,
    route_after_sql_writer,
    route_after_sql_validator,
    route_after_sql_correction,
    route_after_sql_executor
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
def valid_sql():

    return SQLValidationResult(
        is_valid=True,
        validated_sql=SQL
    )


@pytest.fixture
def invalid_sql():

    return SQLValidationResult(
        is_valid=False,
        errors=["Unknown SQL column."]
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


# ==========================================
# PLANNER ROUTING TESTS
# ==========================================

def test_planner_success(state, plan):

    state["plan"] = plan

    assert route_after_planner(state) == "sql_writer"


def test_planner_missing_plan(state):

    assert route_after_planner(state) == END


def test_planner_unsupported(state):

    state["plan"] = QueryPlan(
        intent="unsupported"
    )

    state["status"] = "unsupported"

    assert route_after_planner(state) == END


def test_planner_clarification(state):

    state["plan"] = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question="Best seller by which metric?"
    )

    state["status"] = "clarification"

    assert route_after_planner(state) == END


def test_planner_error(state):

    state["status"] = "error"

    assert route_after_planner(state) == END


def test_planner_unsupported_without_status(state):

    state["plan"] = QueryPlan(
        intent="unsupported"
    )

    assert route_after_planner(state) == END


def test_planner_clarification_without_status(state):

    state["plan"] = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question="Which metric?"
    )

    assert route_after_planner(state) == END


# ==========================================
# SQL WRITER ROUTING TESTS
# ==========================================

def test_writer_success(state, generation_result):

    state["generation_result"] = generation_result

    assert route_after_sql_writer(state) == "sql_validator"


def test_writer_missing_sql(state):

    assert route_after_sql_writer(state) == END


def test_writer_error(state, generation_result):

    state["generation_result"] = generation_result

    state["status"] = "error"

    assert route_after_sql_writer(state) == END


def test_writer_blank_sql(state):

    state["generation_result"] = SQLGenerationResult(
        sql="   ",
        explanation="Invalid empty query."
    )

    assert route_after_sql_writer(state) == END


# ==========================================
# SQL VALIDATOR ROUTING TESTS
# ==========================================

def test_validator_success(state, valid_sql):

    state["validation_result"] = valid_sql

    assert route_after_sql_validator(state) == "sql_executor"


def test_validator_missing_result(state):

    assert route_after_sql_validator(state) == END


def test_validator_application_error(state, valid_sql):

    state["validation_result"] = valid_sql

    state["status"] = "error"

    assert route_after_sql_validator(state) == END


def test_validator_invalid_first_attempt(
    state,
    invalid_sql
):

    state["validation_result"] = invalid_sql

    state["status"] = "validation_failed"

    state["sql_retry_count"] = 0

    state["max_sql_retries"] = 2

    assert route_after_sql_validator(state) == "sql_correction"


def test_validator_invalid_second_attempt(
    state,
    invalid_sql
):

    state["validation_result"] = invalid_sql

    state["status"] = "validation_failed"

    state["sql_retry_count"] = 1

    state["max_sql_retries"] = 2

    assert route_after_sql_validator(state) == "sql_correction"


def test_validator_retry_limit_reached(
    state,
    invalid_sql
):

    state["validation_result"] = invalid_sql

    state["status"] = "validation_failed"

    state["sql_retry_count"] = 2

    state["max_sql_retries"] = 2

    assert route_after_sql_validator(state) == END


def test_validator_retries_disabled(
    state,
    invalid_sql
):

    state["validation_result"] = invalid_sql

    state["status"] = "validation_failed"

    state["max_sql_retries"] = 0

    assert route_after_sql_validator(state) == END


def test_validator_retry_limit_exceeded(
    state,
    invalid_sql
):

    state["validation_result"] = invalid_sql

    state["status"] = "validation_failed"

    state["sql_retry_count"] = 5

    state["max_sql_retries"] = 2

    assert route_after_sql_validator(state) == END


def test_validator_success_after_retry(
    state,
    valid_sql
):

    state["validation_result"] = valid_sql

    state["sql_retry_count"] = 1

    assert route_after_sql_validator(state) == "sql_executor"


def test_validator_inconsistent_failure_status(
    state,
    valid_sql
):

    state["validation_result"] = valid_sql

    state["status"] = "validation_failed"

    assert route_after_sql_validator(state) == END


def test_validator_invalid_without_failure_status(
    state,
    invalid_sql
):

    state["validation_result"] = invalid_sql

    state["status"] = None

    assert route_after_sql_validator(state) == END


def test_validator_blank_validated_sql(state):

    state["validation_result"] = SQLValidationResult(
        is_valid=True,
        validated_sql="   "
    )

    assert route_after_sql_validator(state) == END


def test_validator_valid_with_errors(state):

    state["validation_result"] = SQLValidationResult(
        is_valid=True,
        validated_sql=SQL,
        errors=["Unexpected validation error."]
    )

    assert route_after_sql_validator(state) == END


# ==========================================
# SQL CORRECTION ROUTING TESTS
# ==========================================

def test_correction_success(state, generation_result):

    state["generation_result"] = generation_result

    state["sql_retry_count"] = 1

    assert route_after_sql_correction(state) == "sql_validator"


def test_correction_error(state, generation_result):

    state["generation_result"] = generation_result

    state["status"] = "error"

    assert route_after_sql_correction(state) == END


def test_correction_missing_sql(state):

    assert route_after_sql_correction(state) == END


def test_correction_blank_sql(state):

    state["generation_result"] = SQLGenerationResult(
        sql="   ",
        explanation="Empty correction."
    )

    assert route_after_sql_correction(state) == END


# ==========================================
# SQL EXECUTOR ROUTING TESTS
# ==========================================

def test_executor_success(state, execution_result):

    state["execution_result"] = execution_result

    assert route_after_sql_executor(state) == "explainer"


def test_executor_missing_result(state):

    assert route_after_sql_executor(state) == END


def test_executor_failure(state):

    state["execution_result"] = QueryExecutionResult(
        success=False,
        columns=[],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01,
        error="QUERY_TIMEOUT: Timeout."
    )

    state["status"] = "execution_failed"

    assert route_after_sql_executor(state) == END


def test_executor_application_error(
    state,
    execution_result
):

    state["execution_result"] = execution_result

    state["status"] = "error"

    assert route_after_sql_executor(state) == END


def test_executor_failure_without_status(state):

    state["execution_result"] = QueryExecutionResult(
        success=False,
        columns=[],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01,
        error="Database error."
    )

    assert route_after_sql_executor(state) == END


def test_executor_empty_successful_result(state):

    state["execution_result"] = QueryExecutionResult(
        success=True,
        columns=["total_orders"],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01
    )

    assert route_after_sql_executor(state) == "explainer"


# ==========================================
# COMMON ROUTING TESTS
# ==========================================

@pytest.mark.parametrize(
    "router",
    [
        route_after_planner,
        route_after_sql_writer,
        route_after_sql_validator,
        route_after_sql_correction,
        route_after_sql_executor
    ]
)
def test_router_does_not_modify_state(state, router):

    original_state = create_initial_state(QUESTION)

    original_state["request_id"] = state["request_id"]

    router(state)

    assert state == original_state


@pytest.mark.parametrize(
    "router",
    [
        route_after_planner,
        route_after_sql_writer,
        route_after_sql_validator,
        route_after_sql_correction,
        route_after_sql_executor
    ]
)
def test_router_stops_on_application_error(state, router):

    state["status"] = "error"

    assert router(state) == END