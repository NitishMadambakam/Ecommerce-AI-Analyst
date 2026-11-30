from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)

from agents.sql_validator_agent import (
    sql_validator_agent
)


def run_tests():

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    test_cases = [

        {
            "name": "Valid SQL",
            "sql": """
                SELECT COUNT(DISTINCT order_id)
                AS total_orders
                FROM orders
            """,
            "expected": True
        },

        {
            "name": "Invalid Column",
            "sql": """
                SELECT COUNT(fake_column)
                FROM orders
            """,
            "expected": False
        },

        {
            "name": "Unauthorized Table",
            "sql": """
                SELECT COUNT(*)
                FROM payments
            """,
            "expected": False
        },

        {
            "name": "Unsafe SQL",
            "sql": "DELETE FROM orders",
            "expected": False
        },

        {
            "name": "Unapproved Function",
            "sql": """
                SELECT UNKNOWN_FUNCTION(order_id)
                FROM orders
            """,
            "expected": False
        }

    ]

    passed = 0

    for test in test_cases:

        print("\n" + "=" * 60)

        print("Test:", test["name"])

        generation_result = SQLGenerationResult(
            sql=test["sql"],
            explanation="SQL validation test.",
            tables_used=["orders"],
            assumptions=[]
        )

        result = sql_validator_agent.validate(
            generation_result=generation_result,
            plan=plan
        )

        print(
            result.model_dump_json(indent=2)
        )

        assert result.is_valid == test["expected"]

        if result.is_valid:

            assert result.validated_sql is not None

            assert not result.errors

        else:

            assert result.validated_sql is None

            assert result.errors

        passed += 1

        print("Status: PASSED")

    print("\n" + "=" * 60)

    print("Total Tests:", len(test_cases))

    print("Passed:", passed)

    print("Failed:", len(test_cases) - passed)


if __name__ == "__main__":

    run_tests()