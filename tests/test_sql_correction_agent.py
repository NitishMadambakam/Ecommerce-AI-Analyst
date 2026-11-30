from unittest.mock import patch

import pytest

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)

from core.exceptions import (
    SQLGenerationError,
    RateLimitExceededError,
    SQLValidationError
)

from agents.sql_correction_agent import (
    SQLCorrectionAgent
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

VALIDATION_ERRORS = [
    "Unknown column: invalid_column"
]


# ==========================================
# TEST FIXTURES
# ==========================================

@pytest.fixture
def agent():

    return SQLCorrectionAgent()


@pytest.fixture
def plan():

    return QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )


@pytest.fixture
def corrected_result():

    return SQLGenerationResult(
        sql=CORRECTED_SQL,
        explanation="Corrected invalid column.",
        tables_used=["orders"]
    )


@pytest.fixture
def context():

    return {
        "required_tables": ["orders"],
        "schema_context": (
            "TABLE orders\n"
            "order_id INT"
        ),
        "metric_context": (
            "Total Orders = COUNT(DISTINCT order_id)"
        ),
        "business_rules": (
            "Use distinct order identifiers."
        ),
        "sql_dialect": "MySQL"
    }


@pytest.fixture
def arguments(plan):

    return {
        "question": QUESTION,
        "plan": plan,
        "previous_sql": PREVIOUS_SQL,
        "validation_errors": VALIDATION_ERRORS.copy(),
        "retry_count": 0,
        "max_retries": 2
    }


@pytest.fixture
def mocked_dependencies(
    plan,
    context,
    corrected_result
):

    with (
        patch(
            "agents.sql_correction_agent."
            "plan_validator.validate",
            return_value=plan
        ) as mock_plan,

        patch(
            "agents.sql_correction_agent."
            "context_builder.build_sql_context",
            return_value=context
        ) as mock_context,

        patch(
            "agents.sql_correction_agent."
            "retry_handler.execute",
            return_value=corrected_result
        ) as mock_llm,

        patch(
            "agents.sql_correction_agent."
            "sql_response_validator.validate",
            return_value=corrected_result
        ) as mock_response
    ):

        yield {
            "plan": mock_plan,
            "context": mock_context,
            "llm": mock_llm,
            "response": mock_response
        }


# ==========================================
# SUCCESSFUL CORRECTION
# ==========================================

def test_successful_correction(
    agent,
    arguments,
    corrected_result,
    mocked_dependencies
):

    result = agent.correct(**arguments)

    assert isinstance(
        result,
        SQLGenerationResult
    )

    assert result == corrected_result

    assert result.sql == CORRECTED_SQL

    assert result.sql != PREVIOUS_SQL


def test_context_builder_called(
    agent,
    arguments,
    mocked_dependencies
):

    agent.correct(**arguments)

    mocked_dependencies[
        "context"
    ].assert_called_once_with(
        table_names=["orders"],
        metric_keys=["total_orders"]
    )


def test_llm_called_once(
    agent,
    arguments,
    mocked_dependencies
):

    agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_called_once()


def test_response_validator_called(
    agent,
    arguments,
    corrected_result,
    mocked_dependencies
):

    agent.correct(**arguments)

    mocked_dependencies[
        "response"
    ].assert_called_once_with(
        corrected_result,
        ["orders"]
    )


# ==========================================
# PROMPT CONTENT
# ==========================================

def test_prompt_contains_correction_context(
    agent,
    arguments,
    mocked_dependencies
):

    agent.correct(**arguments)

    call = mocked_dependencies["llm"].call_args

    prompt = call.kwargs["prompt"]

    assert QUESTION in prompt

    assert PREVIOUS_SQL in prompt

    assert VALIDATION_ERRORS[0] in prompt

    assert '"correction_attempt": 1' in prompt


def test_second_correction_attempt(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["retry_count"] = 1

    agent.correct(**arguments)

    prompt = (
        mocked_dependencies["llm"]
        .call_args.kwargs["prompt"]
    )

    assert '"correction_attempt": 2' in prompt


# ==========================================
# INVALID QUESTIONS
# ==========================================

@pytest.mark.parametrize(
    "question",
    [
        None,
        100,
        "",
        "   ",
        "a" * 2001
    ]
)
def test_invalid_question(
    agent,
    arguments,
    mocked_dependencies,
    question
):

    arguments["question"] = question

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


# ==========================================
# INVALID QUERY PLANS
# ==========================================

def test_invalid_plan(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["plan"] = None

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


def test_unsupported_plan(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["plan"] = QueryPlan(
        intent="unsupported"
    )

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


def test_clarification_plan(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["plan"] = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question="Which metric?"
    )

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


# ==========================================
# INVALID PREVIOUS SQL
# ==========================================

@pytest.mark.parametrize(
    "previous_sql",
    [
        None,
        100,
        "",
        "   ",
        "a" * 20001
    ]
)
def test_invalid_previous_sql(
    agent,
    arguments,
    mocked_dependencies,
    previous_sql
):

    arguments["previous_sql"] = previous_sql

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


# ==========================================
# RETRY POLICY ENFORCEMENT
# ==========================================

def test_retry_limit_reached(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["retry_count"] = 2

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


def test_retries_disabled(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["max_retries"] = 0

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


def test_security_failure_not_retried(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["validation_errors"] = [
        "Security validation failed."
    ]

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


def test_unsafe_previous_sql_rejected(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["previous_sql"] = (
        "DELETE FROM customers"
    )

    # Even misleading validation feedback must
    # not allow unsafe SQL into the correction process.

    arguments["validation_errors"] = [
        "Unknown column."
    ]

    with pytest.raises(SQLValidationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


def test_unknown_failure_not_retried(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["validation_errors"] = [
        "Something went wrong."
    ]

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


def test_missing_validation_errors(
    agent,
    arguments,
    mocked_dependencies
):

    arguments["validation_errors"] = []

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "llm"
    ].assert_not_called()


# ==========================================
# INVALID LLM RESPONSES
# ==========================================

def test_invalid_llm_response(
    agent,
    arguments,
    mocked_dependencies
):

    mocked_dependencies[
        "llm"
    ].return_value = {
        "sql": CORRECTED_SQL
    }

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)

    mocked_dependencies[
        "response"
    ].assert_not_called()


def test_unchanged_sql_rejected(
    agent,
    arguments,
    mocked_dependencies
):

    unchanged = SQLGenerationResult(
        sql=PREVIOUS_SQL,
        explanation="No correction.",
        tables_used=["orders"]
    )

    mocked_dependencies[
        "llm"
    ].return_value = unchanged

    mocked_dependencies[
        "response"
    ].return_value = unchanged

    with pytest.raises(
        SQLGenerationError,
        match="unchanged SQL"
    ):

        agent.correct(**arguments)


# ==========================================
# ERROR HANDLING
# ==========================================

def test_rate_limit_error_propagated(
    agent,
    arguments,
    mocked_dependencies
):

    mocked_dependencies[
        "llm"
    ].side_effect = RateLimitExceededError()

    with pytest.raises(RateLimitExceededError):

        agent.correct(**arguments)


def test_response_validation_error(
    agent,
    arguments,
    mocked_dependencies
):

    mocked_dependencies[
        "response"
    ].side_effect = SQLGenerationError(
        "Invalid SQL response."
    )

    with pytest.raises(SQLGenerationError):

        agent.correct(**arguments)


def test_unexpected_error(
    agent,
    arguments,
    mocked_dependencies
):

    mocked_dependencies[
        "llm"
    ].side_effect = RuntimeError(
        "Internal failure."
    )

    with pytest.raises(
        SQLGenerationError,
        match="Failed to correct SQL"
    ):

        agent.correct(**arguments)


# ==========================================
# INPUT ISOLATION
# ==========================================

def test_validation_errors_not_modified(
    agent,
    arguments,
    mocked_dependencies
):

    original_errors = (
        arguments["validation_errors"].copy()
    )

    agent.correct(**arguments)

    assert (
        arguments["validation_errors"]
        == original_errors
    )


def test_retry_count_not_modified(
    agent,
    arguments,
    mocked_dependencies
):

    agent.correct(**arguments)

    assert arguments["retry_count"] == 0