import pytest

from core.sql_security_validator import (
    sql_security_validator
)

from core.sql_schema_validator import (
    sql_schema_validator
)

from core.sql_join_validator import (
    sql_join_validator
)

from core.exceptions import SQLValidationError


VALID_QUERIES = [

    # 1. No JOIN
    """
    SELECT COUNT(*) FROM orders
    """,

    # 2. Orders and customers
    """
    SELECT o.order_id, c.first_name
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    """,

    # 3. Reverse relationship
    """
    SELECT o.order_id
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    """,

    # 4. Multiple JOINs
    """
    SELECT c.category_name, SUM(oi.quantity)
    FROM orders o
    JOIN order_items oi
        ON o.order_id = oi.order_id
    JOIN products p
        ON oi.product_id = p.product_id
    JOIN categories c
        ON p.category_id = c.category_id
    GROUP BY c.category_name
    """,

    # 5. LEFT JOIN
    """
    SELECT o.order_id, p.amount
    FROM orders o
    LEFT JOIN payments p
        ON o.order_id = p.order_id
    """,

    # 6. Additional JOIN condition
    """
    SELECT o.order_id, p.amount
    FROM orders o
    JOIN payments p
        ON o.order_id = p.order_id
        AND p.payment_status = 'Success'
    """,

    # 7. JOIN inside CTE
    """
    WITH order_data AS (
        SELECT o.order_id, c.first_name
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
    )
    SELECT order_id FROM order_data
    """,

    # 8. JOIN inside subquery
    """
    SELECT x.order_id
    FROM (
        SELECT o.order_id
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
    ) x
    """,

    # 9. Inventory relationship
    """
    SELECT w.warehouse_name, SUM(i.stock_quantity)
    FROM inventory i
    JOIN warehouses w
        ON i.warehouse_id = w.warehouse_id
    GROUP BY w.warehouse_name
    """,

    # 10. Returns relationship
    """
    SELECT SUM(r.refund_amount)
    FROM returns r
    JOIN order_items oi
        ON r.order_item_id = oi.order_item_id
    """
]


@pytest.mark.parametrize("sql", VALID_QUERIES)
def test_valid_joins(sql):

    query = sql_security_validator.validate(sql)

    validated = sql_join_validator.validate(query)

    assert validated is query


INVALID_QUERIES = [

    # 1. Incorrect relationship
    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c
        ON o.order_id = c.customer_id
    """,

    # 2. CROSS JOIN
    """
    SELECT o.order_id
    FROM orders o
    CROSS JOIN customers c
    """,

    # 3. Missing ON condition
    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c
    """,

    # 4. Implicit Cartesian JOIN
    """
    SELECT o.order_id
    FROM orders o, customers c
    """,

    # 5. Always true condition
    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c ON 1 = 1
    """,

    # 6. Unrelated tables
    """
    SELECT o.order_id
    FROM orders o
    JOIN products p
        ON o.order_id = p.product_id
    """,

    # 7. Same-table condition
    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c
        ON o.order_id = o.order_id
    """,

    # 8. Incorrect relationship inside CTE
    """
    WITH order_data AS (
        SELECT o.order_id
        FROM orders o
        JOIN customers c
            ON o.order_id = c.customer_id
    )
    SELECT order_id FROM order_data
    """,

    # 9. JOIN USING
    """
    SELECT order_id
    FROM orders
    JOIN payments USING (order_id)
    """,

    # 10. NATURAL JOIN
    """
    SELECT order_id
    FROM orders
    NATURAL JOIN payments
    """,

    # 11. OR condition bypass
    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
        OR 1 = 1
    """,

    # 12. JOIN does not connect new table
    """
    SELECT o.order_id
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    JOIN products p
        ON o.customer_id = c.customer_id
    """,

    # 13. Unsupported derived table relationship
    """
    WITH order_data AS (
        SELECT order_id FROM orders
    )
    SELECT x.order_id
    FROM order_data x
    JOIN payments p
        ON x.order_id = p.order_id
    """
]


@pytest.mark.parametrize("sql", INVALID_QUERIES)
def test_invalid_joins(sql):

    query = sql_security_validator.validate(sql)

    with pytest.raises(SQLValidationError):

        sql_join_validator.validate(query)


def test_relationship_loading():

    relationships = (
        sql_join_validator.get_relationships()
    )

    # 9 relationships in both directions

    assert len(relationships) == 18

    assert (
        "orders",
        "customer_id",
        "customers",
        "customer_id"
    ) in relationships


def test_reverse_relationship():

    relationships = (
        sql_join_validator.get_relationships()
    )

    assert (
        "customers",
        "customer_id",
        "orders",
        "customer_id"
    ) in relationships


def test_invalid_input():

    with pytest.raises(SQLValidationError):

        sql_join_validator.validate(
            "SELECT * FROM orders"
        )


def test_combined_validation():

    sql = """
        SELECT o.order_id, c.first_name
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
    """

    query = sql_security_validator.validate(sql)

    query = sql_schema_validator.validate(
        query,
        ["orders", "customers"]
    )

    validated = sql_join_validator.validate(query)

    assert validated is query