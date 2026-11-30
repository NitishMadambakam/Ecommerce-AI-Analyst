import pytest
import sqlglot

from core.sql_security_validator import (
    sql_security_validator
)

from core.sql_performance_validator import (
    SQLPerformanceValidator,
    sql_performance_validator
)

from core.exceptions import SQLValidationError


def validate_sql(sql):

    query = sql_security_validator.validate(sql)

    return sql_performance_validator.validate(query)


def get_limit(sql):

    query = sqlglot.parse_one(
        sql,
        read="mysql"
    )

    return int(
        query.args["limit"].expression.this
    )


# ==========================================
# ROW LIMIT TESTS
# ==========================================

def test_missing_limit():

    sql = validate_sql(
        "SELECT order_id FROM orders"
    )

    assert get_limit(sql) == 1000


def test_existing_small_limit():

    sql = validate_sql(
        "SELECT order_id FROM orders LIMIT 10"
    )

    assert get_limit(sql) == 10


def test_existing_large_limit():

    sql = validate_sql(
        "SELECT order_id FROM orders LIMIT 5000"
    )

    assert get_limit(sql) == 1000


def test_exact_limit():

    sql = validate_sql(
        "SELECT order_id FROM orders LIMIT 1000"
    )

    assert get_limit(sql) == 1000


def test_aggregation():

    sql = validate_sql(
        "SELECT COUNT(*) FROM orders"
    )

    assert get_limit(sql) == 1000


def test_ranking():

    sql = validate_sql(
        """
        SELECT product_id, SUM(quantity) AS units
        FROM order_items
        GROUP BY product_id
        ORDER BY units DESC
        LIMIT 5
        """
    )

    assert get_limit(sql) == 5


# ==========================================
# OFFSET TESTS
# ==========================================

def test_valid_offset():

    sql = validate_sql(
        """
        SELECT order_id
        FROM orders
        LIMIT 20 OFFSET 100
        """
    )

    assert get_limit(sql) == 20

    query = sqlglot.parse_one(
        sql,
        read="mysql"
    )

    assert int(
        query.args["offset"].expression.this
    ) == 100


def test_excessive_offset():

    with pytest.raises(SQLValidationError):

        validate_sql(
            """
            SELECT order_id
            FROM orders
            LIMIT 20 OFFSET 50000
            """
        )


# ==========================================
# JOIN COMPLEXITY TESTS
# ==========================================

def test_valid_join_count():

    sql = validate_sql(
        """
        SELECT o.order_id
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
        """
    )

    assert get_limit(sql) == 1000


def test_excessive_joins():

    sql = "SELECT o.order_id FROM orders o"

    for index in range(9):

        sql += (
            f" JOIN customers c{index}"
            f" ON o.customer_id = "
            f"c{index}.customer_id"
        )

    with pytest.raises(SQLValidationError):

        validate_sql(sql)


# ==========================================
# SUBQUERY TESTS
# ==========================================

def test_valid_subquery():

    sql = validate_sql(
        """
        SELECT x.order_id
        FROM (
            SELECT order_id FROM orders
        ) x
        """
    )

    assert get_limit(sql) == 1000


def test_excessive_subqueries():

    sql = "SELECT order_id FROM orders"

    for index in range(6):

        sql = (
            f"SELECT order_id FROM "
            f"({sql}) AS t{index}"
        )

    with pytest.raises(SQLValidationError):

        validate_sql(sql)


# ==========================================
# CTE TESTS
# ==========================================

def test_valid_cte():

    sql = validate_sql(
        """
        WITH order_data AS (
            SELECT order_id FROM orders
        )
        SELECT order_id FROM order_data
        """
    )

    assert get_limit(sql) == 1000


def test_excessive_ctes():

    ctes = []

    for index in range(6):

        ctes.append(
            f"cte{index} AS "
            f"(SELECT order_id FROM orders)"
        )

    sql = (
        "WITH "
        + ", ".join(ctes)
        + " SELECT order_id FROM cte0"
    )

    with pytest.raises(SQLValidationError):

        validate_sql(sql)


def test_recursive_cte():

    with pytest.raises(SQLValidationError):

        validate_sql(
            """
            WITH RECURSIVE numbers AS (
                SELECT 1 AS n
                UNION ALL
                SELECT n + 1
                FROM numbers
                WHERE n < 100
            )
            SELECT n FROM numbers
            """
        )


# ==========================================
# UNION TESTS
# ==========================================

def test_valid_union():

    sql = validate_sql(
        """
        SELECT customer_id FROM customers
        UNION
        SELECT customer_id FROM orders
        """
    )

    assert get_limit(sql) == 1000


def test_excessive_unions():

    sql = " UNION ALL ".join(
        ["SELECT order_id FROM orders"] * 5
    )

    with pytest.raises(SQLValidationError):

        validate_sql(sql)


# ==========================================
# CONFIGURATION AND INPUT TESTS
# ==========================================

def test_invalid_configuration(monkeypatch):

    monkeypatch.setenv(
        "SQL_MAX_JOINS",
        "0"
    )

    with pytest.raises(ValueError):

        SQLPerformanceValidator()


def test_invalid_input():

    with pytest.raises(SQLValidationError):

        sql_performance_validator.validate(
            "SELECT * FROM orders"
        )