import json
import pytest

from decimal import Decimal
from datetime import date, datetime
from unittest.mock import patch

from core.agent_schemas import (
    SQLValidationResult,
    QueryExecutionResult
)

from core.exceptions import (
    SQLValidationError,
    QueryExecutionError,
    QueryTimeoutError,
    DatabaseConnectionError
)

from agents.sql_executor_agent import (
    sql_executor_agent
)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def create_validation(
    sql="SELECT COUNT(*) FROM orders",
    is_valid=True,
    errors=None,
    warnings=None
):

    return SQLValidationResult(
        is_valid=is_valid,
        validated_sql=sql if is_valid else None,
        errors=errors or (
            [] if is_valid else ["Validation failed."]
        ),
        warnings=warnings or []
    )


# ==========================================
# MOCK QUERY EXECUTOR
# ==========================================

@pytest.fixture
def mock_executor():

    with patch(
        "agents.sql_executor_agent."
        "query_executor.execute"
    ) as mocked:

        mocked.return_value = {
            "columns": ["total_orders"],
            "rows": [
                {"total_orders": 100000}
            ],
            "row_count": 1,
            "execution_time_seconds": 0.025
        }

        yield mocked


# ==========================================
# 1. SUCCESSFUL EXECUTION
# ==========================================

def test_successful_execution(mock_executor):

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert isinstance(
        result,
        QueryExecutionResult
    )

    assert result.success is True

    assert result.row_count == 1

    assert result.rows[0]["total_orders"] == 100000

    assert result.error is None

    mock_executor.assert_called_once()


def test_correct_sql_forwarded(mock_executor):

    sql = """
        SELECT COUNT(*) AS total_orders
        FROM orders
        LIMIT 1000
    """

    sql_executor_agent.execute(
        create_validation(sql=sql)
    )

    mock_executor.assert_called_once_with(sql)


def test_execution_time(mock_executor):

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.execution_time_seconds == 0.025


def test_validation_warnings_allowed(mock_executor):

    validation = create_validation(
        warnings=["Large estimated row scan."]
    )

    result = sql_executor_agent.execute(
        validation
    )

    assert result.success is True


# ==========================================
# 2. MULTIPLE AND EMPTY RESULTS
# ==========================================

def test_multiple_rows(mock_executor):

    mock_executor.return_value = {
        "columns": ["city", "total_orders"],
        "rows": [
            {
                "city": "Hyderabad",
                "total_orders": 5000
            },
            {
                "city": "Bangalore",
                "total_orders": 4500
            }
        ],
        "row_count": 2,
        "execution_time_seconds": 0.05
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is True

    assert result.row_count == 2

    assert len(result.rows) == 2


def test_empty_results(mock_executor):

    mock_executor.return_value = {
        "columns": ["order_id"],
        "rows": [],
        "row_count": 0,
        "execution_time_seconds": 0.01
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is True

    assert result.row_count == 0

    assert result.rows == []

    assert result.columns == ["order_id"]


# ==========================================
# 3. SERIALIZATION TESTS
# ==========================================

def test_decimal_serialization(mock_executor):

    mock_executor.return_value = {
        "columns": ["revenue"],
        "rows": [
            {
                "revenue": Decimal("1250000.75")
            }
        ],
        "row_count": 1,
        "execution_time_seconds": 0.03
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is True

    assert result.rows[0]["revenue"] == (
        "1250000.75"
    )


def test_date_serialization(mock_executor):

    mock_executor.return_value = {
        "columns": ["order_date"],
        "rows": [
            {
                "order_date": date(2026, 10, 1)
            }
        ],
        "row_count": 1,
        "execution_time_seconds": 0.02
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is True

    assert result.rows[0]["order_date"] == (
        "2026-10-01"
    )


def test_datetime_serialization(mock_executor):

    mock_executor.return_value = {
        "columns": ["order_date"],
        "rows": [
            {
                "order_date": datetime(
                    2026, 10, 1, 10, 30
                )
            }
        ],
        "row_count": 1,
        "execution_time_seconds": 0.02
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is True

    assert result.rows[0]["order_date"] == (
        "2026-10-01T10:30:00"
    )


def test_null_serialization(mock_executor):

    mock_executor.return_value = {
        "columns": ["delivery_date"],
        "rows": [
            {"delivery_date": None}
        ],
        "row_count": 1,
        "execution_time_seconds": 0.01
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is True

    assert result.rows[0]["delivery_date"] is None


def test_json_compatibility(mock_executor):

    result = sql_executor_agent.execute(
        create_validation()
    )

    encoded = json.dumps(
        result.model_dump(),
        allow_nan=False
    )

    decoded = json.loads(encoded)

    assert decoded["success"] is True

    assert decoded["row_count"] == 1


# ==========================================
# 4. INPUT VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "invalid_input",
    [
        None,
        "SELECT * FROM orders",
        {},
        100
    ]
)
def test_invalid_input(
    invalid_input,
    mock_executor
):

    result = sql_executor_agent.execute(
        invalid_input
    )

    assert result.success is False

    assert result.error is not None

    mock_executor.assert_not_called()


def test_failed_validation(mock_executor):

    validation = create_validation(
        is_valid=False
    )

    result = sql_executor_agent.execute(
        validation
    )

    assert result.success is False

    assert result.rows == []

    assert result.columns == []

    mock_executor.assert_not_called()


def test_validation_with_errors(mock_executor):

    validation = create_validation(
        errors=["Invalid SQL."]
    )

    result = sql_executor_agent.execute(
        validation
    )

    assert result.success is False

    mock_executor.assert_not_called()


def test_empty_validated_sql(mock_executor):

    validation = create_validation(
        sql="   "
    )

    result = sql_executor_agent.execute(
        validation
    )

    assert result.success is False

    mock_executor.assert_not_called()


# ==========================================
# 5. DATABASE ERROR HANDLING
# ==========================================

@pytest.mark.parametrize(
    "exception,expected_code",
    [
        (
            QueryTimeoutError("Query timed out."),
            "QUERY_TIMEOUT"
        ),
        (
            DatabaseConnectionError(
                "Connection failed."
            ),
            "DATABASE_CONNECTION_ERROR"
        ),
        (
            QueryExecutionError(
                "Execution failed."
            ),
            "QUERY_EXECUTION_ERROR"
        ),
        (
            SQLValidationError(
                "Unsafe SQL."
            ),
            "SQL_VALIDATION_ERROR"
        )
    ]
)
def test_application_errors(
    exception,
    expected_code,
    mock_executor
):

    mock_executor.side_effect = exception

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is False

    assert expected_code in result.error

    assert result.row_count == 0

    assert result.rows == []

    assert result.columns == []


# ==========================================
# 6. UNEXPECTED ERROR HANDLING
# ==========================================

def test_unexpected_error(mock_executor):

    mock_executor.side_effect = RuntimeError(
        "Sensitive internal database details"
    )

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is False

    assert "Sensitive internal database details" not in (
        result.error
    )

    assert result.rows == []


def test_serialization_failure(mock_executor):

    mock_executor.return_value = {
        "columns": ["invalid_value"],
        "rows": [
            {"invalid_value": object()}
        ],
        "row_count": 1,
        "execution_time_seconds": 0.01
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is False

    assert "Result Serialization" in result.error

    assert result.rows == []


def test_inconsistent_row_count(mock_executor):

    mock_executor.return_value = {
        "columns": ["total_orders"],
        "rows": [
            {"total_orders": 100000}
        ],
        "row_count": 10,
        "execution_time_seconds": 0.01
    }

    result = sql_executor_agent.execute(
        create_validation()
    )

    assert result.success is False

    assert result.rows == []


# ==========================================
# 7. SECURITY REVALIDATION
# ==========================================

UNSAFE_QUERIES = [

    "DELETE FROM orders",

    "DROP TABLE customers",

    "UPDATE orders SET order_status = 'Cancelled'",

    "SELECT SLEEP(10) FROM orders",

    "SELECT * FROM mysql.user",

    "SELECT * FROM orders; DELETE FROM orders",

    "SELECT UNKNOWN_FUNCTION(order_id) FROM orders"
]


@pytest.mark.parametrize("sql", UNSAFE_QUERIES)
def test_unsafe_sql_never_reaches_database(sql):

    # Deliberately fabricate an approved result
    # to verify independent security checks.

    validation = create_validation(
        sql=sql,
        is_valid=True
    )

    with patch(
        "database.query_executor.get_readonly_engine"
    ) as mocked_engine:

        result = sql_executor_agent.execute(
            validation
        )

        assert result.success is False

        assert result.rows == []

        assert result.validated_sql is None if hasattr(
            result, "validated_sql"
        ) else True

        assert "SQL_VALIDATION_ERROR" in result.error

        mocked_engine.assert_not_called()