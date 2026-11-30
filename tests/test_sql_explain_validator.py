import pytest

from core.sql_explain_validator import (
    sql_explain_validator
)

from core.exceptions import SQLValidationError


# ==========================================
# LIVE DATABASE VALIDATION
# ==========================================

VALID_QUERIES = [

    # Simple aggregation
    """
    SELECT COUNT(*) FROM orders
    """,

    # Date filter
    """
    SELECT COUNT(*)
    FROM orders
    WHERE order_date >= '2026-10-01'
    AND order_date < '2026-11-01'
    """,

    # JOIN
    """
    SELECT o.order_id, c.first_name
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    LIMIT 10
    """,

    # Revenue
    """
    SELECT ROUND(
        SUM(
            oi.quantity * oi.unit_price *
            (1 - COALESCE(
                oi.discount_percent, 0
            ) / 100)
        ), 2
    ) AS revenue
    FROM orders o
    JOIN order_items oi
        ON o.order_id = oi.order_id
    WHERE o.order_status = 'Delivered'
    """,

    # Ranking
    """
    SELECT
        product_id,
        SUM(quantity) AS units
    FROM order_items
    GROUP BY product_id
    ORDER BY units DESC
    LIMIT 5
    """,

    # CTE
    """
    WITH delivered_orders AS (
        SELECT order_id
        FROM orders
        WHERE order_status = 'Delivered'
    )
    SELECT COUNT(*)
    FROM delivered_orders
    """
]


@pytest.mark.parametrize("sql", VALID_QUERIES)
def test_valid_queries(sql):

    result = sql_explain_validator.validate(sql)

    assert result["is_valid"] is True

    assert len(result["execution_plan"]) > 0

    assert isinstance(result["warnings"], list)


# ==========================================
# DATABASE ERROR TESTS
# ==========================================

INVALID_QUERIES = [

    "SELECT fake_column FROM orders",

    "SELECT order_id FROM fake_table",

    "SELECT x.order_id FROM orders o",

    """
    SELECT order_id
    FROM orders
    WHERE fake_column = 100
    """
]


@pytest.mark.parametrize("sql", INVALID_QUERIES)
def test_invalid_queries(sql):

    with pytest.raises(SQLValidationError):

        sql_explain_validator.validate(sql)


# ==========================================
# SECURITY TESTS
# ==========================================

UNSAFE_QUERIES = [

    "DELETE FROM orders",

    "DROP TABLE customers",

    "SELECT SLEEP(10)",

    "SELECT * FROM mysql.user",

    "SELECT * FROM orders; DELETE FROM orders"
]


@pytest.mark.parametrize("sql", UNSAFE_QUERIES)
def test_unsafe_queries(sql):

    with pytest.raises(SQLValidationError):

        sql_explain_validator.validate(sql)


# ==========================================
# EXECUTION PLAN ANALYSIS
# ==========================================

def test_full_table_scan():

    execution_plan = [
        {
            "table": "orders",
            "type": "ALL",
            "rows": 50000,
            "Extra": ""
        }
    ]

    warnings = sql_explain_validator.analyze_plan(
        execution_plan
    )

    assert any(
        "Full table scan" in warning
        for warning in warnings
    )


def test_large_row_scan():

    execution_plan = [
        {
            "table": "order_items",
            "type": "ALL",
            "rows": 300000,
            "Extra": ""
        }
    ]

    warnings = sql_explain_validator.analyze_plan(
        execution_plan
    )

    assert any(
        "Large estimated row scan" in warning
        for warning in warnings
    )


def test_temporary_table():

    execution_plan = [
        {
            "table": "orders",
            "type": "range",
            "rows": 500,
            "Extra": "Using temporary"
        }
    ]

    warnings = sql_explain_validator.analyze_plan(
        execution_plan
    )

    assert any(
        "Temporary table" in warning
        for warning in warnings
    )


def test_filesort():

    execution_plan = [
        {
            "table": "products",
            "type": "ALL",
            "rows": 2000,
            "Extra": "Using filesort"
        }
    ]

    warnings = sql_explain_validator.analyze_plan(
        execution_plan
    )

    assert any(
        "Additional sorting" in warning
        for warning in warnings
    )


def test_efficient_query():

    execution_plan = [
        {
            "table": "orders",
            "type": "const",
            "rows": 1,
            "Extra": ""
        }
    ]

    warnings = sql_explain_validator.analyze_plan(
        execution_plan
    )

    assert warnings == []


def test_duplicate_warnings():

    step = {
        "table": "orders",
        "type": "ALL",
        "rows": 50000,
        "Extra": ""
    }

    warnings = sql_explain_validator.analyze_plan(
        [step, step]
    )

    assert len(warnings) == 1