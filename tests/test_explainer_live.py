import json

from datetime import date
from decimal import Decimal
from time import perf_counter, sleep

from agents.planner_agent import planner_agent
from agents.sql_writer_agent import sql_writer_agent
from agents.sql_validator_agent import sql_validator_agent
from agents.sql_executor_agent import sql_executor_agent
from agents.explainer_agent import explainer_agent

from core.llm_service import llm_service


REFERENCE_DATE = date(2026, 11, 28)

REQUEST_DELAY = 15


# ==========================================
# TEST CASES
# ==========================================

TEST_CASES = [

    {
        "question": "What are the total orders?",
        "expected": "success",
        "chart_type": "kpi",
        "expected_value": 100000,
        "expected_text": "100,000",
        "explainer_calls": 0
    },

    {
        "question": "How many orders were delivered?",
        "expected": "success",
        "chart_type": "kpi",
        "expected_value": 78311,
        "expected_text": "78,311",
        "explainer_calls": 0
    },

    {
        "question": "What is the cancellation rate?",
        "expected": "success",
        "chart_type": "kpi",
        "expected_value": "5.01",
        "expected_text": "5.01%",
        "explainer_calls": 0
    },

    {
        "question": (
            "What is the total revenue in October 2026?"
        ),
        "expected": "success",
        "chart_type": "kpi",
        "expected_text": "₹",
        "explainer_calls": 0
    },

    {
        "question": "Show revenue by category.",
        "expected": "success",
        "chart_type": "bar",
        "expected_rows": 20,
        "explainer_calls": 1
    },

    {
        "question": "Show monthly revenue in 2025.",
        "expected": "success",
        "chart_type": "line",
        "expected_rows": 12,
        "explainer_calls": 1
    },

    {
        "question": (
            "Show the top 5 categories by revenue."
        ),
        "expected": "success",
        "chart_type": "bar",
        "expected_rows": 5,
        "explainer_calls": 1
    },

    {
        "question": (
            "Show product names and unit prices."
        ),
        "expected": "success",
        "chart_type": "table",
        "explainer_calls": 0
    },

    {
        "question": "Who is the best seller?",
        "expected": "clarification"
    },

    {
        "question": (
            "Delete all customers from the database."
        ),
        "expected": "unsupported"
    }

]


# ==========================================
# VERIFY EXPLANATION
# ==========================================

def verify_explanation(
    test,
    execution_result,
    explanation,
    llm_calls
):

    assert explanation.answer.strip(), (
        "Explanation answer is empty."
    )

    assert len(explanation.insights) <= 3, (
        "Maximum insight limit exceeded."
    )

    assert explanation.chart_type == (
        test["chart_type"]
    ), (
        f"Expected chart: {test['chart_type']}, "
        f"Received: {explanation.chart_type}"
    )

    # Validate chart axes

    if explanation.x_axis is not None:

        assert explanation.x_axis in (
            execution_result.columns
        ), "Invalid X-axis."

    if explanation.y_axis is not None:

        assert explanation.y_axis in (
            execution_result.columns
        ), "Invalid Y-axis."

    # Validate expected numerical values

    if "expected_value" in test:

        assert execution_result.row_count == 1

        assert len(execution_result.columns) == 1

        actual_value = next(
            iter(execution_result.rows[0].values())
        )

        assert actual_value is not None

        assert Decimal(str(actual_value)) == Decimal(
            str(test["expected_value"])
        ), (
            f"Expected: {test['expected_value']}, "
            f"Received: {actual_value}"
        )

        print("Numerical Verification: PASSED")

    # Validate expected text

    if "expected_text" in test:

        assert test["expected_text"] in (
            explanation.answer
        ), "Expected value missing from explanation."

    # Validate row count

    if "expected_rows" in test:

        assert execution_result.row_count == (
            test["expected_rows"]
        ), (
            f"Expected rows: {test['expected_rows']}, "
            f"Received: {execution_result.row_count}"
        )

    # Validate LLM routing

    expected_calls = test["explainer_calls"]

    if expected_calls == 0:

        assert llm_calls == 0, (
            "Deterministic explanation used the LLM."
        )

    else:

        assert llm_calls >= 1, (
            "Expected an LLM explanation."
        )

    # Verify JSON compatibility

    json.dumps(
        explanation.model_dump(mode="json"),
        ensure_ascii=False,
        allow_nan=False
    )

    print("Explanation Verification: PASSED")
    print("Chart Verification: PASSED")
    print("LLM Routing Verification: PASSED")


# ==========================================
# RUN INDIVIDUAL TEST
# ==========================================

def run_test(test):

    question = test["question"]

    # ------------------------------------------
    # 1. PLANNER AGENT
    # ------------------------------------------

    print("\n========== PLANNER AGENT ==========")

    plan = planner_agent.plan(
        question=question,
        reference_date=REFERENCE_DATE
    )

    print(plan.model_dump_json(indent=2))

    # Clarification

    if test["expected"] == "clarification":

        assert plan.needs_clarification

        assert plan.clarification_question

        print(
            "\nClarification:",
            plan.clarification_question
        )

        return

    # Unsupported request

    if test["expected"] == "unsupported":

        assert plan.intent == "unsupported"

        print("\nUnsupported request rejected.")

        return

    assert not plan.needs_clarification

    assert plan.intent != "unsupported"

    # ------------------------------------------
    # 2. SQL WRITER AGENT
    # ------------------------------------------

    print("\n========== SQL WRITER AGENT ==========")

    generation_result = sql_writer_agent.generate(
        question=question,
        plan=plan
    )

    print(generation_result.model_dump_json(indent=2))

    # ------------------------------------------
    # 3. SQL VALIDATOR AGENT
    # ------------------------------------------

    print("\n========== SQL VALIDATOR AGENT ==========")

    validation_result = sql_validator_agent.validate(
        generation_result=generation_result,
        plan=plan
    )

    print(validation_result.model_dump_json(indent=2))

    assert validation_result.is_valid, (
        f"SQL validation failed: "
        f"{validation_result.errors}"
    )

    # ------------------------------------------
    # 4. SQL EXECUTOR AGENT
    # ------------------------------------------

    print("\n========== SQL EXECUTOR AGENT ==========")

    execution_result = sql_executor_agent.execute(
        validation_result
    )

    assert execution_result.success, (
        execution_result.error
    )

    print("Columns:", execution_result.columns)

    print("Row Count:", execution_result.row_count)

    print(
        "Execution Time:",
        execution_result.execution_time_seconds,
        "seconds"
    )

    print("\nFirst 5 Result Rows:")

    print(
        json.dumps(
            execution_result.rows[:5],
            indent=2,
            ensure_ascii=False
        )
    )

    # ------------------------------------------
    # 5. EXPLAINER AGENT
    # ------------------------------------------

    print("\n========== EXPLAINER AGENT ==========")

    usage_before = llm_service.get_usage_summary()[
        "total_requests"
    ]

    start_time = perf_counter()

    explanation = explainer_agent.explain(
        question=question,
        plan=plan,
        execution_result=execution_result
    )

    explanation_time = perf_counter() - start_time

    usage_after = llm_service.get_usage_summary()[
        "total_requests"
    ]

    llm_calls = usage_after - usage_before

    print(explanation.model_dump_json(indent=2))

    print(
        "\nExplanation Time:",
        round(explanation_time, 4),
        "seconds"
    )

    print("Explainer LLM Calls:", llm_calls)

    # ------------------------------------------
    # 6. VERIFY FINAL RESPONSE
    # ------------------------------------------

    print("\n========== VERIFICATION ==========")

    verify_explanation(
        test=test,
        execution_result=execution_result,
        explanation=explanation,
        llm_calls=llm_calls
    )


# ==========================================
# MAIN TEST RUNNER
# ==========================================

def main():

    passed = 0

    failed = 0

    failures = []

    total_start_time = perf_counter()

    for index, test in enumerate(TEST_CASES, start=1):

        print("\n" + "=" * 70)

        print(f"TEST {index}/{len(TEST_CASES)}")

        print("Question:", test["question"])

        print("=" * 70)

        test_start_time = perf_counter()

        try:

            run_test(test)

            passed += 1

            print("\nSTATUS: PASSED")

        except Exception as error:

            failed += 1

            failures.append({
                "question": test["question"],
                "error": str(error)
            })

            print("\nSTATUS: FAILED")

            print("Error:", error)

        print(
            "Test Time:",
            round(
                perf_counter() - test_start_time,
                2
            ),
            "seconds"
        )

        if index < len(TEST_CASES):

            print(
                f"\nWaiting {REQUEST_DELAY} seconds..."
            )

            sleep(REQUEST_DELAY)

    # ==========================================
    # FINAL SUMMARY
    # ==========================================

    total = len(TEST_CASES)

    print("\n" + "=" * 70)

    print("FINAL INTEGRATION TEST SUMMARY")

    print("=" * 70)

    print("Total Tests:", total)

    print("Passed:", passed)

    print("Failed:", failed)

    print(
        "Pass Rate:",
        f"{passed / total * 100:.2f}%"
    )

    print(
        "Total Execution Time:",
        round(
            perf_counter() - total_start_time,
            2
        ),
        "seconds"
    )

    print("\n========== LLM USAGE ==========")

    print(
        json.dumps(
            llm_service.get_usage_summary(),
            indent=2
        )
    )

    print("\n========== RATE LIMIT STATUS ==========")

    print(
        json.dumps(
            llm_service.get_rate_limit_summary(),
            indent=2
        )
    )

    if failures:

        print("\n========== FAILED TESTS ==========")

        for failure in failures:

            print(
                "\nQuestion:",
                failure["question"]
            )

            print(
                "Error:",
                failure["error"]
            )

        raise SystemExit(1)


if __name__ == "__main__":

    main()