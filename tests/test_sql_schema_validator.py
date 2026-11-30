import pytest

from sqlglot import exp

from core.sql_security_validator import (
    sql_security_validator
)

from core.sql_schema_validator import (
    sql_schema_validator
)

from core.exceptions import SQLValidationError


# ==========================================
# VALID QUERY TEST CASES
# ==========================================

VALID_QUERIES = [

    # 1. Simple column
    (
        "SELECT order_id FROM orders",
        ["orders"]
    ),

    # 2. Multiple columns
    (
        "SELECT order_id, order_date FROM orders",
        ["orders"]
    ),

    # 3. Qualified column
    (
        "SELECT o.order_id FROM orders o",
        ["orders"]
    ),

    # 4. Aggregation
    (
        """
        SELECT COUNT(DISTINCT order_id)
        AS total_orders
        FROM orders
        """,
        ["orders"]
    ),

    # 5. JOIN
    (
        """
        SELECT o.order_id, c.first_name
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
        """,
        ["orders", "customers"]
    ),

    # 6. CTE
    (
        """
        WITH order_data AS (
            SELECT order_id
            FROM orders
        )
        SELECT order_id
        FROM order_data
        """,
        ["orders"]
    ),

    # 7. Subquery
    (
        """
        SELECT x.order_id
        FROM (
            SELECT order_id
            FROM orders
        ) x
        """,
        ["orders"]
    ),

    # 8. Aggregate alias
    (
        """
        SELECT
            product_id,
            SUM(quantity) AS units_sold
        FROM order_items
        GROUP BY product_id
        ORDER BY units_sold DESC
        """,
        ["order_items"]
    ),

    # 9. UNION
    (
        """
        SELECT customer_id FROM customers
        UNION
        SELECT customer_id FROM orders
        """,
        ["customers", "orders"]
    ),

    # 10. Wildcard
    (
        "SELECT * FROM products",
        ["products"]
    ),

    # 11. WHERE column
    (
        """
        SELECT order_id
        FROM orders
        WHERE order_status = 'Delivered'
        """,
        ["orders"]
    ),

    # 12. Revenue calculation
    (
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
        ["orders", "order_items"]
    )
]


@pytest.mark.parametrize(
    "sql,allowed_tables",
    VALID_QUERIES
)
def test_valid_queries(sql, allowed_tables):

    query = sql_security_validator.validate(sql)

    validated = sql_schema_validator.validate(
        query,
        allowed_tables
    )

    assert isinstance(validated, exp.Expression)

    assert validated is query


# ==========================================
# INVALID QUERY TEST CASES
# ==========================================

INVALID_QUERIES = [

    # 1. Unknown table
    (
        "SELECT * FROM fake_table",
        ["orders"]
    ),

    # 2. Unknown column
    (
        "SELECT fake_column FROM orders",
        ["orders"]
    ),

    # 3. Invalid table alias
    (
        "SELECT x.order_id FROM orders o",
        ["orders"]
    ),

    # 4. Invalid qualified column
    (
        "SELECT o.fake_column FROM orders o",
        ["orders"]
    ),

    # 5. Unauthorized context table
    (
        "SELECT * FROM payments",
        ["orders"]
    ),

    # 6. Ambiguous column
    (
        """
        SELECT customer_id
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
        """,
        ["orders", "customers"]
    ),

    # 7. Invalid JOIN column
    (
        """
        SELECT o.order_id
        FROM orders o
        JOIN customers c
            ON o.fake_column = c.customer_id
        """,
        ["orders", "customers"]
    ),

    # 8. Invalid CTE column
    (
        """
        WITH order_data AS (
            SELECT order_id
            FROM orders
        )
        SELECT fake_column
        FROM order_data
        """,
        ["orders"]
    ),

    # 9. Invalid subquery column
    (
        """
        SELECT x.fake_column
        FROM (
            SELECT order_id
            FROM orders
        ) x
        """,
        ["orders"]
    ),

    # 10. Invalid WHERE column
    (
        """
        SELECT order_id
        FROM orders
        WHERE fake_status = 'Delivered'
        """,
        ["orders"]
    ),

    # 11. Invalid GROUP BY column
    (
        """
        SELECT COUNT(*)
        FROM orders
        GROUP BY fake_column
        """,
        ["orders"]
    ),

    # 12. Invalid ORDER BY column
    (
        """
        SELECT order_id
        FROM orders
        ORDER BY fake_column
        """,
        ["orders"]
    ),

    # 13. No physical table
    (
        "SELECT 100 AS total_orders",
        ["orders"]
    ),

    # 14. Unauthorized nested table
    (
        """
        SELECT order_id
        FROM orders
        WHERE order_id IN (
            SELECT order_id
            FROM payments
        )
        """,
        ["orders"]
    )
]


@pytest.mark.parametrize(
    "sql,allowed_tables",
    INVALID_QUERIES
)
def test_invalid_queries(sql, allowed_tables):

    query = sql_security_validator.validate(sql)

    with pytest.raises(SQLValidationError):

        sql_schema_validator.validate(
            query,
            allowed_tables
        )


# ==========================================
# SCHEMA CONSTRUCTION
# ==========================================

def test_schema_construction():

    schema = sql_schema_validator.build_schema(
        ["orders", "customers"]
    )

    assert "orders" in schema

    assert "customers" in schema

    assert "order_id" in schema["orders"]

    assert "customer_id" in schema["customers"]

    assert "products" not in schema


# ==========================================
# INVALID SCHEMA TABLE
# ==========================================

def test_invalid_schema_table():

    with pytest.raises(SQLValidationError):

        sql_schema_validator.build_schema(
            ["fake_table"]
        )


# ==========================================
# EMPTY ALLOWED TABLES
# ==========================================

def test_empty_allowed_tables():

    query = sql_security_validator.validate(
        "SELECT order_id FROM orders"
    )

    with pytest.raises(SQLValidationError):

        sql_schema_validator.validate(
            query,
            []
        )


# ==========================================
# INVALID QUERY EXPRESSION
# ==========================================

def test_invalid_query_expression():

    with pytest.raises(SQLValidationError):

        sql_schema_validator.validate(
            "SELECT order_id FROM orders",
            ["orders"]
        )


# ==========================================
# CTE PHYSICAL TABLE EXTRACTION
# ==========================================

def test_cte_table_extraction():

    query = sql_security_validator.validate(
        """
        WITH order_data AS (
            SELECT order_id
            FROM orders
        )
        SELECT order_id
        FROM order_data
        """
    )

    tables = sql_schema_validator.extract_tables(
        query
    )

    assert tables == {"orders"}