import pytest

from database.query_executor import query_executor

from core.exceptions import SQLValidationError


# ==========================================
# 1. SINGLE KPI
# ==========================================

def test_total_orders():

    result = query_executor.execute(
        """
        SELECT COUNT(DISTINCT order_id)
        AS total_orders
        FROM orders
        """
    )

    assert result["row_count"] == 1

    assert result["columns"] == ["total_orders"]

    assert result["rows"][0]["total_orders"] == 100000


# ==========================================
# 2. MULTIPLE ROWS
# ==========================================

def test_multiple_rows():

    result = query_executor.execute(
        """
        SELECT order_id, order_status
        FROM orders
        ORDER BY order_id
        LIMIT 10
        """
    )

    assert result["row_count"] == 10

    assert result["columns"] == [
        "order_id",
        "order_status"
    ]


# ==========================================
# 3. GROUPED RESULTS
# ==========================================

def test_grouped_results():

    result = query_executor.execute(
        """
        SELECT
            order_status,
            COUNT(*) AS total_orders
        FROM orders
        GROUP BY order_status
        """
    )

    assert result["row_count"] == 5

    total = sum(
        row["total_orders"]
        for row in result["rows"]
    )

    assert total == 100000


# ==========================================
# 4. JOIN QUERY
# ==========================================

def test_join_query():

    result = query_executor.execute(
        """
        SELECT
            o.order_id,
            c.city
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
        LIMIT 10
        """
    )

    assert result["row_count"] == 10

    assert result["columns"] == [
        "order_id",
        "city"
    ]


# ==========================================
# 5. AUTOMATIC ROW LIMIT
# ==========================================

def test_automatic_row_limit():

    result = query_executor.execute(
        "SELECT order_id FROM orders"
    )

    assert result["row_count"] == 1000


# ==========================================
# 6. EXCESSIVE ROW LIMIT
# ==========================================

def test_excessive_row_limit():

    result = query_executor.execute(
        """
        SELECT order_id
        FROM orders
        LIMIT 5000
        """
    )

    assert result["row_count"] == 1000


# ==========================================
# 7. EMPTY RESULTS
# ==========================================

def test_empty_results():

    result = query_executor.execute(
        """
        SELECT order_id
        FROM orders
        WHERE order_id = -1
        """
    )

    assert result["row_count"] == 0

    assert result["rows"] == []

    assert result["columns"] == ["order_id"]


# ==========================================
# 8. EXECUTION TIME
# ==========================================

def test_execution_time():

    result = query_executor.execute(
        "SELECT COUNT(*) FROM orders"
    )

    assert result["execution_time_seconds"] >= 0


# ==========================================
# 9. MONTHLY REVENUE
# ==========================================

def test_monthly_revenue():

    result = query_executor.execute(
        """
        SELECT
            DATE_FORMAT(
                o.order_date, '%Y-%m'
            ) AS month,

            ROUND(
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
            AND o.order_date >= '2025-01-01'
            AND o.order_date < '2026-01-01'

        GROUP BY DATE_FORMAT(
            o.order_date, '%Y-%m'
        )

        ORDER BY month ASC
        """
    )

    assert result["row_count"] == 12

    assert result["columns"] == [
        "month",
        "revenue"
    ]

    assert result["rows"][0]["month"] == "2025-01"

    assert result["rows"][-1]["month"] == "2025-12"

    assert all(
        row["revenue"] > 0
        for row in result["rows"]
    )


# ==========================================
# 10. DUPLICATE COLUMN NAMES
# ==========================================

def test_duplicate_columns():

    with pytest.raises(SQLValidationError):

        query_executor.execute(
            """
            SELECT
                order_id AS value,
                customer_id AS value
            FROM orders
            LIMIT 10
            """
        )


# ==========================================
# 11. SECURITY TESTS
# ==========================================

UNSAFE_QUERIES = [

    "DELETE FROM orders",

    "DROP TABLE orders",

    "UPDATE orders SET order_status = 'Cancelled'",

    "SELECT SLEEP(10) FROM orders",

    "SELECT * FROM mysql.user",

    "SELECT * FROM orders; DELETE FROM orders",

    "SELECT UNKNOWN_FUNCTION(order_id) FROM orders"
]


@pytest.mark.parametrize("sql", UNSAFE_QUERIES)
def test_unsafe_queries(sql):

    with pytest.raises(SQLValidationError):

        query_executor.execute(sql)

from unittest.mock import patch

from sqlalchemy.exc import OperationalError

from core.exceptions import (
    QueryExecutionError,
    QueryTimeoutError,
    DatabaseConnectionError
)


def test_database_execution_error():

    with pytest.raises(QueryExecutionError):

        query_executor.execute(
            "SELECT fake_column FROM orders"
        )


def test_database_connection_error():

    simulated_error = OperationalError(
        statement=None,
        params=None,
        orig=Exception(
            2003,
            "Connection refused"
        )
    )

    with patch(
        "database.query_executor.get_readonly_engine",
        side_effect=simulated_error
    ):

        with pytest.raises(DatabaseConnectionError):

            query_executor.execute(
                "SELECT COUNT(*) FROM orders"
            )


def test_database_query_timeout():

    simulated_error = OperationalError(
        statement=None,
        params=None,
        orig=Exception(
            3024,
            "Maximum execution time exceeded"
        )
    )

    with patch(
        "database.query_executor.get_readonly_engine"
    ) as mocked_engine:

        engine = mocked_engine.return_value

        connection = (
            engine.connect.return_value
            .__enter__.return_value
        )

        connection.exec_driver_sql.side_effect = (
            simulated_error
        )

        with pytest.raises(QueryTimeoutError):

            query_executor.execute(
                "SELECT COUNT(*) FROM orders"
            )

        engine.dispose.assert_called_once()