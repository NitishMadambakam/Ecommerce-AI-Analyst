from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)

from agents.sql_validator_agent import (
    sql_validator_agent
)

from core.sql_correction_policy import (
    sql_correction_policy
)


# ==========================================
# QUERY PLAN
# ==========================================

PLAN = QueryPlan(
    intent="aggregation",
    metrics=["total_orders"],
    required_tables=["orders"]
)


# ==========================================
# TEST CASES
# ==========================================

TEST_CASES = [
    {
        "name": "Valid SQL",
        "sql": (
            "SELECT COUNT(DISTINCT order_id) "
            "AS total_orders FROM orders"
        ),
        "expected_valid": True,
        "expected_retry": False
    },
    {
        "name": "Unknown column",
        "sql": (
            "SELECT COUNT(invalid_column) "
            "AS total_orders FROM orders"
        ),
        "expected_valid": False,
        "expected_retry": True
    },
    {
        "name": "Unknown table",
        "sql": (
            "SELECT COUNT(order_id) "
            "AS total_orders FROM invalid_orders"
        ),
        "expected_valid": False,
        "expected_retry": True
    },
    {
        "name": "DELETE statement",
        "sql": "DELETE FROM orders",
        "expected_valid": False,
        "expected_retry": False
    },
    {
        "name": "Blocked SQL function",
        "sql": (
            "SELECT SLEEP(10) "
            "FROM orders"
        ),
        "expected_valid": False,
        "expected_retry": False
    },
    {
        "name": "Multiple SQL statements",
        "sql": (
            "SELECT COUNT(*) FROM orders; "
            "DELETE FROM orders;"
        ),
        "expected_valid": False,
        "expected_retry": False
    }
]


# ==========================================
# RUN INDIVIDUAL TEST
# ==========================================

def run_test(test_case):

    print("\n" + "=" * 60)

    print("TEST:", test_case["name"])

    print("=" * 60)

    print("SQL:", test_case["sql"])

    generation_result = SQLGenerationResult(
        sql=test_case["sql"],
        explanation="SQL validation test.",
        tables_used=["orders"]
    )

    # Execute actual SQL validator.

    validation_result = (
        sql_validator_agent.validate(
            generation_result=generation_result,
            plan=PLAN
        )
    )

    print("\nValidation Result:")

    print(
        validation_result.model_dump_json(
            indent=2
        )
    )

    # Check actual correction eligibility.

    can_retry = sql_correction_policy.can_retry(
        validation_errors=validation_result.errors,
        retry_count=0,
        max_retries=2
    )

    print("\nExpected Valid:",
          test_case["expected_valid"])

    print("Actual Valid:",
          validation_result.is_valid)

    print("Expected Retry:",
          test_case["expected_retry"])

    print("Actual Retry:", can_retry)

    passed = (
        validation_result.is_valid
        == test_case["expected_valid"]
        and can_retry
        == test_case["expected_retry"]
    )

    print(
        "\nTEST STATUS:",
        "PASSED" if passed else "FAILED"
    )

    return passed


# ==========================================
# MAIN
# ==========================================

def main():

    passed = 0

    failed = 0

    print("\nREAL SQL CORRECTION POLICY TESTING")

    for test_case in TEST_CASES:

        try:

            if run_test(test_case):

                passed += 1

            else:

                failed += 1

        except Exception as error:

            failed += 1

            print("TEST ERROR:", str(error))

    print("\n" + "=" * 60)

    print("FINAL TEST SUMMARY")

    print("=" * 60)

    print("Total Tests:", len(TEST_CASES))

    print("Passed:", passed)

    print("Failed:", failed)

    print(
        "Success Rate:",
        f"{passed / len(TEST_CASES) * 100:.2f}%"
    )

    assert failed == 0, (
        f"{failed} compatibility tests failed."
    )


if __name__ == "__main__":

    main()