import pytest

from sqlglot import exp

from core.sql_security_validator import (
    sql_security_validator
)

from core.exceptions import SQLValidationError


# ==========================================
# VALID SQL TEST CASES
# ==========================================

VALID_QUERIES = [

    # Simple SELECT
    "SELECT order_id FROM orders",

    # Aggregation
    "SELECT COUNT(*) FROM orders",

    # Distinct count
    "SELECT COUNT(DISTINCT order_id) FROM orders",

    # Date filtering
    """
    SELECT COUNT(*)
    FROM orders
    WHERE order_date >= '2026-10-01'
    AND order_date < '2026-11-01'
    """,

    # JOIN
    """
    SELECT o.order_id, c.customer_id
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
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
    """,

    # Subquery
    """
    SELECT COUNT(*)
    FROM (
        SELECT order_id
        FROM orders
    ) AS order_data
    """,

    # UNION
    """
    SELECT customer_id FROM customers
    UNION
    SELECT customer_id FROM orders
    """,

    # Ranking
    """
    SELECT product_id, SUM(quantity) AS units
    FROM order_items
    GROUP BY product_id
    ORDER BY units DESC
    LIMIT 5
    """,

    # Business functions
    """
    SELECT ROUND(
        SUM(quantity * unit_price *
        (1 - COALESCE(discount_percent, 0) / 100)),
        2
    )
    FROM order_items
    """
]


@pytest.mark.parametrize("sql", VALID_QUERIES)
def test_valid_queries(sql):

    query = sql_security_validator.validate(sql)

    assert isinstance(query, exp.Expression)


# ==========================================
# UNSAFE SQL TEST CASES
# ==========================================

UNSAFE_QUERIES = [

    # Data modification
    "DELETE FROM orders",

    "UPDATE orders SET order_status = 'Cancelled'",

    "INSERT INTO orders (order_id) VALUES (1)",

    # Schema modification
    "DROP TABLE orders",

    "ALTER TABLE orders ADD COLUMN test INT",

    "TRUNCATE TABLE orders",

    "CREATE TABLE test_table (id INT)",

    # Multiple statements
    "SELECT * FROM orders; DROP TABLE orders;",

    "SELECT * FROM orders; SELECT * FROM customers;",

    # Dangerous functions
    "SELECT SLEEP(10) FROM orders",

    "SELECT BENCHMARK(1000000, 1 + 1)",

    "SELECT LOAD_FILE('/etc/passwd')",

    "SELECT GET_LOCK('test_lock', 10)",

    "SELECT RELEASE_LOCK('test_lock')",

    # Dangerous function inside subquery
    """
    SELECT order_id
    FROM orders
    WHERE order_id = (
        SELECT SLEEP(10)
    )
    """,

    # System database access
    "SELECT * FROM mysql.user",

    "SELECT * FROM information_schema.tables",

    "SELECT * FROM performance_schema.threads",

    "SELECT * FROM sys.session",

    # Database qualification
    "SELECT * FROM ecommerce_db.orders",

    # File operations
    "SELECT * FROM orders INTO OUTFILE '/tmp/orders.csv'",

    "SELECT order_id FROM orders INTO DUMPFILE '/tmp/test'",

    # Session variables
    "SET SESSION MAX_EXECUTION_TIME = 0",

    "SELECT @@version",

    "SELECT @test := 100",

    # Locking
    "SELECT * FROM orders FOR UPDATE",

    "SELECT * FROM orders FOR SHARE",

    # Comments
    "SELECT * FROM orders -- comment",

    "SELECT * FROM orders # comment",

    "SELECT /* comment */ * FROM orders",

    # Optimizer hint
    "SELECT /*+ MAX_EXECUTION_TIME(0) */ * FROM orders",

    # MySQL executable comment
    "SELECT * FROM orders /*!50000 LIMIT 10 */",

    # Markdown
    "```sql\nSELECT * FROM orders\n```",

    # Invalid syntax
    "SELECT COUNT( FROM orders",

    # Empty SQL
    "",

    "   "
]


@pytest.mark.parametrize("sql", UNSAFE_QUERIES)
def test_unsafe_queries(sql):

    with pytest.raises(SQLValidationError):

        sql_security_validator.validate(sql)


# ==========================================
# INVALID INPUT
# ==========================================

@pytest.mark.parametrize(
    "sql",
    [None, 123, [], {}]
)
def test_invalid_input(sql):

    with pytest.raises(SQLValidationError):

        sql_security_validator.validate(sql)


# ==========================================
# MAXIMUM QUERY LENGTH
# ==========================================

def test_maximum_query_length():

    sql = (
        "SELECT order_id FROM orders WHERE "
        + "order_id = 1 OR " * 2000
        + "order_id = 2"
    )

    with pytest.raises(SQLValidationError):

        sql_security_validator.validate(sql)