import pytest

from core.pipeline_error_handler import (
    pipeline_error_handler
)

from core.agent_schemas import QueryExecutionResult

from core.exceptions import (
    RateLimitExceededError,
    LLMTimeoutError,
    LLMAuthenticationError,
    LLMServiceUnavailableError
)

from workflow.sequential_pipeline import pipeline


# ==========================================
# TEST HELPER
# ==========================================

def create_failed_execution(error):

    return QueryExecutionResult(
        success=False,
        columns=[],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01,
        error=error
    )


# ==========================================
# INVALID INPUT
# ==========================================

def test_invalid_input():

    result = pipeline_error_handler.handle_invalid_input(
        "Question cannot be empty."
    )

    assert result.error_code == "INVALID_INPUT"

    assert result.stage == "input"

    assert not result.retryable


# ==========================================
# VALIDATION FAILURE
# ==========================================

def test_validation_failure():

    result = (
        pipeline_error_handler.handle_validation_failure()
    )

    assert result.error_code == "SQL_VALIDATION_ERROR"

    assert result.stage == "sql_validator"

    assert not result.retryable


# ==========================================
# EXECUTION FAILURE CLASSIFICATION
# ==========================================

@pytest.mark.parametrize(
    "raw_error,expected_code,retryable",
    [

        (
            "QUERY_TIMEOUT: Query exceeded timeout.",
            "QUERY_TIMEOUT",
            False
        ),

        (
            "DATABASE_CONNECTION_ERROR: Connection lost.",
            "DATABASE_CONNECTION_ERROR",
            True
        ),

        (
            "SQL_VALIDATION_ERROR: Invalid query.",
            "SQL_VALIDATION_ERROR",
            False
        ),

        (
            "QUERY_EXECUTION_ERROR: Database error.",
            "QUERY_EXECUTION_ERROR",
            False
        ),

        (
            "Unknown database failure.",
            "QUERY_EXECUTION_ERROR",
            False
        )

    ]
)
def test_execution_failure(
    raw_error,
    expected_code,
    retryable
):

    execution_result = create_failed_execution(
        raw_error
    )

    result = (
        pipeline_error_handler.handle_execution_failure(
            execution_result
        )
    )

    assert result.error_code == expected_code

    assert result.retryable == retryable

    assert result.stage == "sql_executor"


# ==========================================
# APPLICATION ERROR CLASSIFICATION
# ==========================================

@pytest.mark.parametrize(
    "error",
    [
        RateLimitExceededError(),
        LLMTimeoutError(),
        LLMAuthenticationError(),
        LLMServiceUnavailableError()
    ]
)
def test_application_errors(error):

    result = (
        pipeline_error_handler.handle_application_error(
            error=error,
            stage="planner"
        )
    )

    assert result.error_code == error.error_code

    assert result.retryable == error.retryable

    assert result.stage == "planner"

    assert result.message == error.default_message


# ==========================================
# UNEXPECTED ERROR
# ==========================================

def test_unexpected_error():

    result = (
        pipeline_error_handler.handle_unexpected_error(
            stage="sql_writer"
        )
    )

    assert result.error_code == "APPLICATION_ERROR"

    assert result.stage == "sql_writer"

    assert not result.retryable


def test_unknown_application_error():

    result = (
        pipeline_error_handler.handle_application_error(
            error=RuntimeError("Internal failure"),
            stage="planner"
        )
    )

    assert result.error_code == "APPLICATION_ERROR"


# ==========================================
# SENSITIVE ERROR INFORMATION
# ==========================================

def test_sensitive_database_error():

    execution_result = create_failed_execution(
        "DATABASE_CONNECTION_ERROR: "
        "mysql://root:secret_password@localhost"
    )

    result = (
        pipeline_error_handler.handle_execution_failure(
            execution_result
        )
    )

    assert "secret_password" not in result.message

    assert "mysql://" not in result.message

    assert "localhost" not in result.message


def test_sensitive_application_error():

    error = LLMAuthenticationError(
        "Invalid API key: secret_api_key"
    )

    result = (
        pipeline_error_handler.handle_application_error(
            error=error,
            stage="planner"
        )
    )

    assert "secret_api_key" not in result.message


# ==========================================
# PIPELINE INVALID INPUT INTEGRATION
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
def test_pipeline_invalid_input(question):

    response = pipeline.run(question)

    assert response.status == "error"

    assert response.current_stage == "input"

    assert response.error.error_code == "INVALID_INPUT"

    assert response.plan is None

    assert response.generation_result is None

    assert response.execution_result is None

    assert response.usage.total_requests == 0