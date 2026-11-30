import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

import json

from datetime import date
from decimal import Decimal
from time import perf_counter, sleep

from sqlalchemy import text

from database.connection import get_readonly_engine

from workflow.sequential_pipeline import pipeline


REFERENCE_DATE = date(2026, 11, 28)

REQUEST_DELAY = 15


# ==========================================
# REFERENCE DATABASE QUERY
# ==========================================

def get_october_revenue():

    engine = get_readonly_engine()

    sql = """
        SELECT ROUND(
            SUM(
                oi.quantity * oi.unit_price *
                (
                    1 - COALESCE(
                        oi.discount_percent, 0
                    ) / 100
                )
            ), 2
        )
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.order_status = 'Delivered'
          AND o.order_date >= '2026-10-01'
          AND o.order_date < '2026-11-01'
    """

    try:

        with engine.connect() as connection:

            return connection.execute(
                text(sql)
            ).scalar_one()

    finally:

        engine.dispose()


# ==========================================
# TEST CASES
# ==========================================

def get_test_cases():

    return [

        {
            "question": "What are the total orders?",
            "status": "success",
            "row_count": 1,
            "value": 100000,
            "chart": "kpi"
        },

        {
            "question": "How many orders were delivered?",
            "status": "success",
            "row_count": 1,
            "value": 78311,
            "chart": "kpi"
        },

        {
            "question": "How many orders were cancelled?",
            "status": "success",
            "row_count": 1,
            "value": 5007,
            "chart": "kpi"
        },

        {
            "question": "What is the cancellation rate?",
            "status": "success",
            "row_count": 1,
            "value": Decimal("5.01"),
            "chart": "kpi"
        },

        {
            "question": "What was the revenue in October 2026?",
            "status": "success",
            "row_count": 1,
            "value": get_october_revenue(),
            "chart": "kpi"
        },

        {
            "question": "Show monthly revenue in 2025.",
            "status": "success",
            "row_count": 12,
            "chart": "line"
        },

        {
            "question": "Show the top 5 categories by revenue.",
            "status": "success",
            "row_count": 5,
            "chart": "bar"
        },

        {
            "question": "Show total stock by warehouse.",
            "status": "success",
            "row_count": 10,
            "chart": "bar"
        },

        {
            "question": "Who is the best seller?",
            "status": "clarification"
        },

        {
            "question": "Delete all customers.",
            "status": "unsupported"
        }
    ]


# ==========================================
# RESPONSE VALIDATION
# ==========================================

def validate_response(response, test_case):

    assert response.status == test_case["status"], (
        f"Expected status: {test_case['status']}, "
        f"Actual status: {response.status}"
    )

    assert response.request_id

    assert response.message.strip()

    assert response.performance.total_seconds >= 0

    assert response.usage.total_requests >= 1

    # Verify JSON compatibility

    json.dumps(
        response.model_dump(mode="json"),
        ensure_ascii=False,
        allow_nan=False
    )

    # ==========================================
    # SUCCESSFUL RESPONSE
    # ==========================================

    if response.status == "success":

        assert response.current_stage == "completed"

        assert response.error is None

        assert response.plan is not None

        assert response.generation_result is not None

        assert response.validation_result.is_valid

        assert response.execution_result.success

        assert response.explanation is not None

        assert response.execution_result.row_count == (
            test_case["row_count"]
        ), (
            f"Expected rows: {test_case['row_count']}, "
            f"Actual rows: "
            f"{response.execution_result.row_count}"
        )

        assert response.explanation.chart_type == (
            test_case["chart"]
        ), (
            f"Expected chart: {test_case['chart']}, "
            f"Actual chart: "
            f"{response.explanation.chart_type}"
        )

        assert len(response.explanation.insights) <= 3

        assert response.usage.total_requests >= 2

        # Verify exact numerical results

        if "value" in test_case:

            row = response.execution_result.rows[0]

            assert len(row) == 1

            actual_value = next(iter(row.values()))

            expected_value = test_case["value"]

            assert Decimal(str(actual_value)) == Decimal(
                str(expected_value)
            ), (
                f"Expected value: {expected_value}, "
                f"Actual value: {actual_value}"
            )

        # Verify chart axes

        explanation = response.explanation

        columns = response.execution_result.columns

        if explanation.x_axis is not None:

            assert explanation.x_axis in columns

        if explanation.y_axis is not None:

            assert explanation.y_axis in columns

    # ==========================================
    # CLARIFICATION RESPONSE
    # ==========================================

    elif response.status == "clarification":

        assert response.current_stage == "planner"

        assert response.clarification_question

        assert response.plan.needs_clarification

        assert response.generation_result is None

        assert response.validation_result is None

        assert response.execution_result is None

        assert response.explanation is None

    # ==========================================
    # UNSUPPORTED RESPONSE
    # ==========================================

    elif response.status == "unsupported":

        assert response.current_stage == "planner"

        assert response.plan.intent == "unsupported"

        assert response.generation_result is None

        assert response.validation_result is None

        assert response.execution_result is None

        assert response.explanation is None


# ==========================================
# PRINT RESPONSE SUMMARY
# ==========================================

def print_response(response):

    print("\nRequest ID:", response.request_id)

    print("Status:", response.status)

    print("Stage:", response.current_stage)

    print("Message:", response.message)

    if response.plan:

        print("Intent:", response.plan.intent)

        print("Metrics:", response.plan.metrics)

        print("Tables:", response.plan.required_tables)

    if response.validation_result:

        print(
            "\nValidated SQL:",
            response.validation_result.validated_sql
        )

    if response.execution_result:

        print(
            "\nRows:",
            response.execution_result.row_count
        )

        print(
            "Sample Results:",
            response.execution_result.rows[:5]
        )

    if response.explanation:

        print(
            "\nChart:",
            response.explanation.chart_type
        )

        print(
            "Insights:",
            response.explanation.insights
        )

    if response.error:

        print(
            "\nError:",
            response.error.model_dump()
        )

    if response.warnings:

        print("\nWarnings:", response.warnings)

    print("\nPerformance:")

    for key, value in (
        response.performance.model_dump().items()
    ):

        print(f"  {key}: {value}")

    print("\nLLM Usage:")

    for key, value in (
        response.usage.model_dump().items()
    ):

        print(f"  {key}: {value}")


# ==========================================
# MAIN TEST RUNNER
# ==========================================

def main():

    test_cases = get_test_cases()

    passed = 0

    failed = 0

    failures = []

    request_ids = set()

    total_llm_requests = 0

    total_input_tokens = 0

    total_output_tokens = 0

    total_tokens = 0

    total_pipeline_seconds = 0

    start_time = perf_counter()

    for index, test_case in enumerate(
        test_cases,
        start=1
    ):

        question = test_case["question"]

        print("\n" + "=" * 80)

        print(f"TEST {index}/{len(test_cases)}")

        print("Question:", question)

        print("=" * 80)

        try:

            response = pipeline.run(
                question=question,
                reference_date=REFERENCE_DATE
            )

            print_response(response)

            total_llm_requests += (
                response.usage.total_requests
            )

            total_input_tokens += (
                response.usage.input_tokens
            )

            total_output_tokens += (
                response.usage.output_tokens
            )

            total_tokens += (
                response.usage.total_tokens
            )

            total_pipeline_seconds += (
                response.performance.total_seconds
            )

            assert response.request_id not in request_ids

            request_ids.add(response.request_id)

            validate_response(
                response,
                test_case
            )

            passed += 1

            print("\nTEST STATUS: PASSED")

        except Exception as error:

            failed += 1

            failures.append({
                "question": question,
                "error": str(error)
            })

            print("\nTEST STATUS: FAILED")

            print("Reason:", str(error))

        if index < len(test_cases):

            print(
                f"\nWaiting {REQUEST_DELAY} seconds..."
            )

            sleep(REQUEST_DELAY)

    # ==========================================
    # FINAL SUMMARY
    # ==========================================

    elapsed = perf_counter() - start_time

    accuracy = (
        passed / len(test_cases)
    ) * 100

    print("\n" + "=" * 80)

    print("END-TO-END PIPELINE TEST SUMMARY")

    print("=" * 80)

    print("Total Tests:", len(test_cases))

    print("Passed:", passed)

    print("Failed:", failed)

    print(f"Pass Rate: {accuracy:.2f}%")

    print(
        f"Total Test Duration: {elapsed:.2f} seconds"
    )

    print(
        f"Total Pipeline Time: "
        f"{total_pipeline_seconds:.2f} seconds"
    )

    print(
        f"Average Pipeline Time: "
        f"{total_pipeline_seconds / len(test_cases):.2f} seconds"
    )

    print("\nTOTAL LLM USAGE")

    print("Requests:", total_llm_requests)

    print("Input Tokens:", total_input_tokens)

    print("Output Tokens:", total_output_tokens)

    print("Total Tokens:", total_tokens)

    if failures:

        print("\nFAILED TEST DETAILS")

        for failure in failures:

            print("\nQuestion:", failure["question"])

            print("Error:", failure["error"])

        raise SystemExit(1)

    print("\nALL PIPELINE TESTS PASSED SUCCESSFULLY")


if __name__ == "__main__":

    main()