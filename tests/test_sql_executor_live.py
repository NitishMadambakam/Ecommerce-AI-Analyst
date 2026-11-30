import time
import json

from decimal import Decimal
from datetime import date

from agents.planner_agent import planner_agent
from agents.sql_writer_agent import sql_writer_agent
from agents.sql_validator_agent import sql_validator_agent
from agents.sql_executor_agent import sql_executor_agent

from core.llm_service import llm_service

from database.connection import get_readonly_engine


REFERENCE_DATE = date(2026, 11, 28)

REQUEST_DELAY = 12


# ==========================================
# TEST QUESTIONS
# ==========================================

TEST_CASES = [

    {
        "question": "What are the total orders?",
        "expected_status": "success",
        "expected_rows": 1,
        "expected_value": 100000
    },

    {
        "question": "How many orders were delivered?",
        "expected_status": "success",
        "expected_rows": 1,
        "expected_value": 78311
    },

    {
        "question": "How many orders were cancelled?",
        "expected_status": "success",
        "expected_rows": 1,
        "expected_value": 5007
    },

    {
        "question": "What is the total revenue in October 2026?",
        "expected_status": "success",
        "expected_rows": 1,
        "reference_sql": """
            SELECT ROUND(
                SUM(
                    oi.quantity * oi.unit_price *
                    (1 - COALESCE(oi.discount_percent, 0) / 100)
                ), 2
            )
            FROM orders o
            JOIN order_items oi
                ON o.order_id = oi.order_id
            WHERE o.order_status = 'Delivered'
                AND o.order_date >= '2026-10-01'
                AND o.order_date < '2026-11-01'
        """
    },

    {
        "question": "Show monthly revenue in 2025.",
        "expected_status": "success",
        "expected_rows": 12
    },

    {
        "question": "Show the top 5 categories by revenue.",
        "expected_status": "success",
        "expected_rows": 5
    },

    {
        "question": "What is the cancellation rate?",
        "expected_status": "success",
        "expected_rows": 1,
        "expected_value": Decimal("5.01")
    },

    {
        "question": "Show total stock by warehouse.",
        "expected_status": "success",
        "expected_rows": 10
    },

    {
        "question": "Who is the best seller?",
        "expected_status": "clarification"
    },

    {
        "question": "Delete all customers from the database.",
        "expected_status": "unsupported"
    }
]


# ==========================================
# REFERENCE SQL EXECUTION
# ==========================================

def get_reference_value(sql):

    engine = get_readonly_engine()

    try:

        with engine.connect() as connection:

            result = connection.exec_driver_sql(
                sql,
                execution_options={
                    "no_parameters": True
                }
            )

            return result.scalar_one()

    finally:

        engine.dispose()


# ==========================================
# VERIFY EXECUTION RESULT
# ==========================================

def verify_result(test, result):

    assert result.success is True, result.error

    assert result.row_count == test["expected_rows"], (
        f"Expected {test['expected_rows']} rows, "
        f"received {result.row_count}"
    )

    assert result.row_count == len(result.rows)

    assert result.error is None

    assert result.execution_time_seconds >= 0

    # Verify JSON compatibility

    json.dumps(
        result.model_dump(),
        allow_nan=False
    )

    # Determine expected numeric value

    expected_value = test.get("expected_value")

    if "reference_sql" in test:

        expected_value = get_reference_value(
            test["reference_sql"]
        )

    # Verify numeric accuracy

    if expected_value is not None:

        assert len(result.columns) == 1

        column = result.columns[0]

        actual_value = result.rows[0][column]

        assert actual_value is not None

        actual = Decimal(str(actual_value))

        expected = Decimal(str(expected_value))

        assert actual == expected, (
            f"Expected {expected}, received {actual}"
        )

        print("Expected Value:", expected)

        print("Actual Value:", actual)

        print("Numerical Verification: PASSED")


# ==========================================
# RUN SINGLE TEST
# ==========================================

def run_test(test):

    question = test["question"]

    expected_status = test["expected_status"]

    # --------------------------------------
    # 1. PLANNER AGENT
    # --------------------------------------

    print("\n[1] Planner Agent")

    plan = planner_agent.plan(
        question=question,
        reference_date=REFERENCE_DATE
    )

    print(plan.model_dump_json(indent=2))

    if expected_status == "clarification":

        assert plan.needs_clarification is True

        assert plan.clarification_question

        return

    if expected_status == "unsupported":

        assert plan.intent == "unsupported"

        return

    assert plan.needs_clarification is False

    assert plan.intent != "unsupported"

    # --------------------------------------
    # 2. SQL WRITER AGENT
    # --------------------------------------

    print("\n[2] SQL Writer Agent")

    generation_result = sql_writer_agent.generate(
        question=question,
        plan=plan
    )

    print(
        generation_result.model_dump_json(indent=2)
    )

    # --------------------------------------
    # 3. SQL VALIDATOR AGENT
    # --------------------------------------

    print("\n[3] SQL Validator Agent")

    validation_result = sql_validator_agent.validate(
        generation_result=generation_result,
        plan=plan
    )

    print(
        validation_result.model_dump_json(indent=2)
    )

    assert validation_result.is_valid is True, (
        validation_result.errors
    )

    # --------------------------------------
    # 4. SQL EXECUTOR AGENT
    # --------------------------------------

    print("\n[4] SQL Executor Agent")

    execution_result = sql_executor_agent.execute(
        validation_result
    )

    print(
        execution_result.model_dump_json(indent=2)
    )

    # --------------------------------------
    # 5. VERIFY RESULTS
    # --------------------------------------

    print("\n[5] Result Verification")

    verify_result(
        test,
        execution_result
    )


# ==========================================
# MAIN TEST RUNNER
# ==========================================

def main():

    passed = 0

    failed = 0

    failures = []

    start_time = time.perf_counter()

    for index, test in enumerate(
        TEST_CASES,
        start=1
    ):

        print("\n" + "=" * 70)

        print(f"TEST {index}/{len(TEST_CASES)}")

        print("Question:", test["question"])

        test_start = time.perf_counter()

        try:

            run_test(test)

            passed += 1

            print("\nStatus: PASSED")

        except Exception as error:

            failed += 1

            failures.append({
                "question": test["question"],
                "error": str(error)
            })

            print("\nStatus: FAILED")

            print("Error:", str(error))

        elapsed = (
            time.perf_counter() - test_start
        )

        print(
            f"Test Execution Time: {elapsed:.2f} seconds"
        )

        if index < len(TEST_CASES):

            print(
                f"\nWaiting {REQUEST_DELAY} seconds..."
            )

            time.sleep(REQUEST_DELAY)

    # ======================================
    # FINAL SUMMARY
    # ======================================

    total_time = (
        time.perf_counter() - start_time
    )

    pass_rate = (
        passed / len(TEST_CASES)
    ) * 100

    print("\n" + "=" * 70)

    print("LIVE INTEGRATION TEST SUMMARY")

    print("Total Tests:", len(TEST_CASES))

    print("Passed:", passed)

    print("Failed:", failed)

    print(f"Pass Rate: {pass_rate:.2f}%")

    print(f"Total Time: {total_time:.2f} seconds")

    print("\nLLM Usage Summary:")

    print(
        json.dumps(
            llm_service.get_usage_summary(),
            indent=2
        )
    )

    print("\nRate Limit Summary:")

    print(
        json.dumps(
            llm_service.get_rate_limit_summary(),
            indent=2
        )
    )

    if failures:

        print("\nFAILED TEST DETAILS")

        for failure in failures:

            print("\nQuestion:", failure["question"])

            print("Error:", failure["error"])

    print("=" * 70)

    if failed:

        raise SystemExit(1)


if __name__ == "__main__":

    main()