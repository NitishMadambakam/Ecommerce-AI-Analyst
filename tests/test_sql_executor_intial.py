import json

from core.agent_schemas import SQLValidationResult

from agents.sql_executor_agent import (
    sql_executor_agent
)


TEST_CASES = [

    {
        "name": "Total Orders",
        "sql": """
            SELECT COUNT(DISTINCT order_id)
            AS total_orders
            FROM orders
        """,
        "is_valid": True,
        "expected_success": True,
        "expected_rows": 1
    },

    {
        "name": "Multiple Rows",
        "sql": """
            SELECT order_id, order_status
            FROM orders
            ORDER BY order_id
            LIMIT 10
        """,
        "is_valid": True,
        "expected_success": True,
        "expected_rows": 10
    },

    {
        "name": "Decimal Serialization",
        "sql": """
            SELECT ROUND(SUM(amount), 2)
            AS total_payments
            FROM payments
            WHERE payment_status = 'Success'
        """,
        "is_valid": True,
        "expected_success": True,
        "expected_rows": 1
    },

    {
        "name": "Empty Results",
        "sql": """
            SELECT order_id
            FROM orders
            WHERE order_id = -1
        """,
        "is_valid": True,
        "expected_success": True,
        "expected_rows": 0
    },

    {
        "name": "Failed Validation",
        "sql": None,
        "is_valid": False,
        "expected_success": False,
        "expected_rows": 0
    },

    {
        "name": "Unsafe SQL Revalidation",
        "sql": "DELETE FROM orders",
        "is_valid": True,
        "expected_success": False,
        "expected_rows": 0
    }
]


def run_tests():

    passed = 0

    for test in TEST_CASES:

        print("\n" + "=" * 60)

        print("Test:", test["name"])

        validation_result = SQLValidationResult(
            is_valid=test["is_valid"],
            validated_sql=test["sql"],
            errors=(
                []
                if test["is_valid"]
                else ["SQL validation failed."]
            ),
            warnings=[]
        )

        result = sql_executor_agent.execute(
            validation_result
        )

        print(
            result.model_dump_json(indent=2)
        )

        # Verify execution status

        assert result.success == (
            test["expected_success"]
        )

        # Verify row count

        assert result.row_count == (
            test["expected_rows"]
        )

        if result.success:

            assert result.error is None

            assert result.row_count == len(
                result.rows
            )

            # Verify JSON compatibility

            json.dumps(
                result.model_dump(),
                allow_nan=False
            )

        else:

            assert result.error is not None

            assert result.rows == []

            assert result.columns == []

        # Verify actual total orders

        if test["name"] == "Total Orders":

            assert (
                result.rows[0]["total_orders"]
                == 100000
            )

        # Verify decimal serialization

        if test["name"] == "Decimal Serialization":

            assert isinstance(
                result.rows[0]["total_payments"],
                str
            )

        passed += 1

        print("Status: PASSED")

    print("\n" + "=" * 60)

    print("EXECUTOR AGENT TEST SUMMARY")

    print("Total Tests:", len(TEST_CASES))

    print("Passed:", passed)

    print("Failed:", len(TEST_CASES) - passed)


if __name__ == "__main__":

    run_tests()