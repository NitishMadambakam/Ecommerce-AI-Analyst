import pytest
import sqlglot

from unittest.mock import patch

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult
)

from core.exceptions import SQLValidationError

from agents.sql_validator_agent import (
    sql_validator_agent
)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def create_plan(
    metrics=None,
    tables=None,
    intent="aggregation"
):

    return QueryPlan(
        intent=intent,
        metrics=metrics or ["total_orders"],
        required_tables=tables or ["orders"]
    )


def create_generation(sql, tables=None):

    return SQLGenerationResult(
        sql=sql,
        explanation="Validator agent test.",
        tables_used=tables or ["orders"],
        assumptions=[]
    )


def validate(sql, plan=None):

    return sql_validator_agent.validate(
        generation_result=create_generation(sql),
        plan=plan or create_plan()
    )


# ==========================================
# MOCK EXPLAIN FIXTURE
# ==========================================

@pytest.fixture
def mock_explain():

    with patch(
        "agents.sql_validator_agent."
        "sql_explain_validator.validate"
    ) as mocked:

        mocked.return_value = {
            "is_valid": True,
            "execution_plan": [
                {
                    "table": "orders",
                    "type": "index",
                    "rows": 100000
                }
            ],
            "warnings": []
        }

        yield mocked


# ==========================================
# 1. VALID SQL TESTS
# ==========================================

def test_valid_aggregation(mock_explain):

    result = validate(
        """
        SELECT COUNT(DISTINCT order_id)
        AS total_orders
        FROM orders
        """
    )

    assert isinstance(result, SQLValidationResult)

    assert result.is_valid is True

    assert result.validated_sql is not None

    assert result.errors == []

    mock_explain.assert_called_once()


def test_valid_date_filter(mock_explain):

    result = validate(
        """
        SELECT COUNT(DISTINCT order_id)
        FROM orders
        WHERE order_date >= '2026-10-01'
        AND order_date < '2026-11-01'
        """
    )

    assert result.is_valid is True


def test_valid_join(mock_explain):

    plan = create_plan(
        metrics=["total_orders"],
        tables=["orders", "customers"]
    )

    result = validate(
        """
        SELECT c.city,
               COUNT(DISTINCT o.order_id)
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
        GROUP BY c.city
        """,
        plan
    )

    assert result.is_valid is True


def test_valid_revenue(mock_explain):

    plan = create_plan(
        metrics=["revenue"],
        tables=["orders", "order_items"]
    )

    result = validate(
        """
        SELECT ROUND(
            SUM(
                oi.quantity * oi.unit_price *
                (
                    1 - COALESCE(
                        oi.discount_percent, 0
                    ) / 100
                )
            ), 2
        ) AS revenue
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.order_status = 'Delivered'
        """,
        plan
    )

    assert result.is_valid is True


# ==========================================
# 2. SECURITY TESTS
# ==========================================

UNSAFE_QUERIES = [

    "DELETE FROM orders",

    "DROP TABLE orders",

    "UPDATE orders SET order_status = 'Cancelled'",

    "SELECT * FROM orders; DELETE FROM orders",

    "SELECT SLEEP(10) FROM orders",

    "SELECT BENCHMARK(1000000, 1) FROM orders",

    "SELECT LOAD_FILE('/etc/passwd') FROM orders",

    "SELECT * FROM mysql.user",

    "SELECT UNKNOWN_FUNCTION(order_id) FROM orders",

    "SELECT * FROM orders FOR UPDATE",

    "SELECT * FROM orders INTO OUTFILE 'test.csv'",

    "SELECT /*+ MAX_EXECUTION_TIME(0) */ * FROM orders"
]


@pytest.mark.parametrize("sql", UNSAFE_QUERIES)
def test_unsafe_queries(sql, mock_explain):

    result = validate(sql)

    assert result.is_valid is False

    assert result.validated_sql is None

    assert result.errors

    # Unsafe SQL must never reach MySQL EXPLAIN.

    mock_explain.assert_not_called()


# ==========================================
# 3. SCHEMA VALIDATION TESTS
# ==========================================

INVALID_SCHEMA_QUERIES = [

    "SELECT fake_column FROM orders",

    "SELECT order_id FROM fake_table",

    "SELECT x.order_id FROM orders o",

    "SELECT amount FROM payments",

    "SELECT order_id FROM orders WHERE fake_status = 1"
]


@pytest.mark.parametrize(
    "sql",
    INVALID_SCHEMA_QUERIES
)
def test_invalid_schema(sql, mock_explain):

    result = validate(sql)

    assert result.is_valid is False

    assert result.validated_sql is None

    assert result.errors

    mock_explain.assert_not_called()


# ==========================================
# 4. JOIN VALIDATION TESTS
# ==========================================

INVALID_JOINS = [

    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c
        ON o.order_id = c.customer_id
    """,

    """
    SELECT o.order_id
    FROM orders o
    CROSS JOIN customers c
    """,

    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c ON 1 = 1
    """,

    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
        OR 1 = 1
    """
]


@pytest.mark.parametrize("sql", INVALID_JOINS)
def test_invalid_joins(sql, mock_explain):

    plan = create_plan(
        tables=["orders", "customers"]
    )

    result = validate(sql, plan)

    assert result.is_valid is False

    assert result.validated_sql is None

    mock_explain.assert_not_called()


# ==========================================
# 5. PERFORMANCE TESTS
# ==========================================

@pytest.mark.parametrize(
    "sql,expected_limit",
    [
        (
            "SELECT order_id FROM orders",
            1000
        ),
        (
            "SELECT order_id FROM orders LIMIT 10",
            10
        ),
        (
            "SELECT order_id FROM orders LIMIT 5000",
            1000
        )
    ]
)
def test_row_limits(
    sql,
    expected_limit,
    mock_explain
):

    result = validate(sql)

    assert result.is_valid is True

    query = sqlglot.parse_one(
        result.validated_sql,
        read="mysql"
    )

    actual_limit = int(
        query.args["limit"].expression.this
    )

    assert actual_limit == expected_limit

    mock_explain.assert_called_once_with(
        result.validated_sql
    )


def test_excessive_offset(mock_explain):

    result = validate(
        """
        SELECT order_id
        FROM orders
        LIMIT 10 OFFSET 50000
        """
    )

    assert result.is_valid is False

    assert result.validated_sql is None

    mock_explain.assert_not_called()


# ==========================================
# 6. INPUT VALIDATION TESTS
# ==========================================

def test_invalid_generation_result(mock_explain):

    result = sql_validator_agent.validate(
        generation_result="SELECT * FROM orders",
        plan=create_plan()
    )

    assert result.is_valid is False

    mock_explain.assert_not_called()


def test_invalid_plan(mock_explain):

    result = sql_validator_agent.validate(
        generation_result=create_generation(
            "SELECT COUNT(*) FROM orders"
        ),
        plan=None
    )

    assert result.is_valid is False

    mock_explain.assert_not_called()


def test_unsupported_plan(mock_explain):

    plan = QueryPlan(
        intent="unsupported"
    )

    result = validate(
        "SELECT COUNT(*) FROM orders",
        plan
    )

    assert result.is_valid is False

    mock_explain.assert_not_called()


def test_clarification_plan(mock_explain):

    plan = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question=(
            "Which metric should be used?"
        )
    )

    result = validate(
        "SELECT COUNT(*) FROM orders",
        plan
    )

    assert result.is_valid is False

    mock_explain.assert_not_called()


# ==========================================
# 7. EXPLAIN ERROR HANDLING
# ==========================================

def test_explain_failure(mock_explain):

    mock_explain.side_effect = SQLValidationError(
        "MySQL could not validate the query."
    )

    result = validate(
        "SELECT COUNT(*) FROM orders"
    )

    assert result.is_valid is False

    assert result.validated_sql is None

    assert any(
        "EXPLAIN Validation" in error
        for error in result.errors
    )


def test_explain_warnings(mock_explain):

    mock_explain.return_value = {
        "is_valid": True,
        "execution_plan": [{"table": "orders"}],
        "warnings": [
            "Large estimated row scan."
        ]
    }

    result = validate(
        "SELECT COUNT(*) FROM orders"
    )

    assert result.is_valid is True

    assert result.warnings == [
        "Large estimated row scan."
    ]


def test_unexpected_error(mock_explain):

    mock_explain.side_effect = RuntimeError(
        "Unexpected internal failure."
    )

    result = validate(
        "SELECT COUNT(*) FROM orders"
    )

    assert result.is_valid is False

    assert result.validated_sql is None

    assert result.errors

    assert "Unexpected internal failure" not in (
        " ".join(result.errors)
    )

def test_monthly_revenue(mock_explain):

    plan = QueryPlan(
        intent="trend",
        metrics=["revenue"],
        required_tables=["orders", "order_items"],
        dimensions=["month"],
        start_date="2025-01-01",
        end_date="2026-01-01",
        sort_order="ASC"
    )

    sql = """
        SELECT
            DATE_FORMAT(o.order_date, '%Y-%m') AS month,
            ROUND(
                SUM(
                    oi.quantity * oi.unit_price *
                    (1 - COALESCE(oi.discount_percent, 0) / 100)
                ), 2
            ) AS revenue
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.order_status = 'Delivered'
            AND o.order_date >= '2025-01-01'
            AND o.order_date < '2026-01-01'
        GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
        ORDER BY month ASC
    """

    result = sql_validator_agent.validate(
        generation_result=create_generation(
            sql,
            tables=["orders", "order_items"]
        ),
        plan=plan
    )

    assert result.is_valid is True, result.errors

    assert result.validated_sql is not None

    mock_explain.assert_called_once()