import pytest

from core.agent_schemas import SQLGenerationResult

from core.sql_response_validator import (
    SQLResponseValidator
)

from core.exceptions import SQLGenerationError


def create_result(sql, tables, explanation="Test query"):

    return SQLGenerationResult(
        sql=sql,
        explanation=explanation,
        tables_used=tables,
        assumptions=[]
    )


def test_sql_response_validator():

    validator = SQLResponseValidator()

    print("\n===== SQL RESPONSE VALIDATOR TEST =====\n")

    # ==========================================
    # TEST 1: VALID SELECT QUERY
    # ==========================================

    result = create_result(
        "SELECT COUNT(*) FROM orders",
        ["orders"]
    )

    validated = validator.validate(
        result,
        ["orders"]
    )

    assert validated.tables_used == ["orders"]

    print("Valid SELECT Query: PASS")

    # ==========================================
    # TEST 2: VALID JOIN QUERY
    # ==========================================

    result = create_result(
        """
        SELECT o.order_id, c.customer_id
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
        """,
        ["orders", "customers"]
    )

    validated = validator.validate(
        result,
        ["orders", "customers"]
    )

    assert validated.tables_used == [
        "customers",
        "orders"
    ]

    print("Valid JOIN Query: PASS")

    # ==========================================
    # TEST 3: VALID CTE QUERY
    # ==========================================

    result = create_result(
        """
        WITH delivered_orders AS (
            SELECT order_id
            FROM orders
            WHERE order_status = 'Delivered'
        )
        SELECT COUNT(*)
        FROM delivered_orders
        """,
        ["orders"]
    )

    validated = validator.validate(
        result,
        ["orders"]
    )

    assert validated.tables_used == ["orders"]

    print("CTE Table Extraction: PASS")

    # ==========================================
    # TEST 4: VALID SUBQUERY
    # ==========================================

    result = create_result(
        """
        SELECT *
        FROM (
            SELECT order_id
            FROM orders
        ) AS order_data
        """,
        ["orders"]
    )

    validated = validator.validate(
        result,
        ["orders"]
    )

    assert validated.tables_used == ["orders"]

    print("Subquery Table Extraction: PASS")

    # ==========================================
    # TEST 5: EMPTY SQL
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result("   ", []),
            ["orders"]
        )

    print("Empty SQL Rejection: PASS")

    # ==========================================
    # TEST 6: MARKDOWN CODE FENCES
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "```sql\nSELECT * FROM orders\n```",
                ["orders"]
            ),
            ["orders"]
        )

    print("Markdown Rejection: PASS")

    # ==========================================
    # TEST 7: INVALID SQL SYNTAX
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "SELECT COUNT( FROM orders",
                ["orders"]
            ),
            ["orders"]
        )

    print("Invalid SQL Rejection: PASS")

    # ==========================================
    # TEST 8: MULTIPLE STATEMENTS
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "SELECT * FROM orders; "
                "SELECT * FROM customers;",
                ["orders", "customers"]
            ),
            ["orders", "customers"]
        )

    print("Multiple Statement Rejection: PASS")

    # ==========================================
    # TEST 9: NON-SELECT STATEMENTS
    # ==========================================

    for sql in [

        "DELETE FROM orders",

        "UPDATE orders SET order_status = 'Cancelled'",

        "DROP TABLE orders",

        "INSERT INTO orders (order_id) VALUES (1)"

    ]:

        with pytest.raises(SQLGenerationError):

            validator.validate(
                create_result(sql, ["orders"]),
                ["orders"]
            )

    print("Non-SELECT Rejection: PASS")

    # ==========================================
    # TEST 10: UNAUTHORIZED TABLE
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "SELECT * FROM payments",
                ["payments"]
            ),
            ["orders"]
        )

    print("Unauthorized Table Rejection: PASS")

    # ==========================================
    # TEST 11: TABLE METADATA MISMATCH
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "SELECT * FROM orders",
                ["customers"]
            ),
            ["orders", "customers"]
        )

    print("Table Metadata Mismatch: PASS")

    # ==========================================
    # TEST 12: DATABASE-QUALIFIED TABLE
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "SELECT * FROM mysql.user",
                ["user"]
            ),
            ["user"]
        )

    print("Database Qualification Rejection: PASS")

    # ==========================================
    # TEST 13: MISSING PHYSICAL TABLE
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "SELECT 100 AS total_orders",
                []
            ),
            ["orders"]
        )

    print("Missing Physical Table Rejection: PASS")

    # ==========================================
    # TEST 14: EMPTY EXPLANATION
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            create_result(
                "SELECT * FROM orders",
                ["orders"],
                explanation=" "
            ),
            ["orders"]
        )

    print("Empty Explanation Rejection: PASS")

    # ==========================================
    # TEST 15: INVALID RESPONSE TYPE
    # ==========================================

    with pytest.raises(SQLGenerationError):

        validator.validate(
            {"sql": "SELECT * FROM orders"},
            ["orders"]
        )

    print("Invalid Response Type Rejection: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_sql_response_validator()