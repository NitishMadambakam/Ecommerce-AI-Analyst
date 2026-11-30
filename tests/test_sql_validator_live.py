import time

from datetime import date
from time import perf_counter

from agents.planner_agent import planner_agent
from agents.sql_writer_agent import sql_writer_agent
from agents.sql_validator_agent import sql_validator_agent

from core.llm_service import llm_service


REFERENCE_DATE = date(2026, 11, 28)


TEST_CASES = [
    {
        "question": "Show monthly revenue in 2025.",
        "expected": "valid"
    }
]


def run_test(test_case):

    question = test_case["question"]

    expected = test_case["expected"]

    start_time = perf_counter()

    print("\n" + "=" * 70)

    print("Question:", question)

    print("Expected:", expected)

    try:

        # ======================================
        # 1. PLANNER AGENT
        # ======================================

        plan = planner_agent.plan(
            question=question,
            reference_date=REFERENCE_DATE
        )

        print("\n--- QUERY PLAN ---")

        print(plan.model_dump_json(indent=2))

        # Stop unsupported requests

        if plan.intent == "unsupported":

            actual = "unsupported"

        # Stop ambiguous requests

        elif plan.needs_clarification:

            actual = "clarification"

            print(
                "\nClarification:",
                plan.clarification_question
            )

        else:

            # ==================================
            # 2. SQL WRITER AGENT
            # ==================================

            generation_result = (
                sql_writer_agent.generate(
                    question=question,
                    plan=plan
                )
            )

            print("\n--- GENERATED SQL ---")

            print(generation_result.sql)

            # ==================================
            # 3. SQL VALIDATOR AGENT
            # ==================================

            validation_result = (
                sql_validator_agent.validate(
                    generation_result=generation_result,
                    plan=plan
                )
            )

            print("\n--- VALIDATION RESULT ---")

            print(
                validation_result.model_dump_json(
                    indent=2
                )
            )

            actual = (
                "valid"
                if validation_result.is_valid
                else "invalid"
            )

        passed = actual == expected

        elapsed = perf_counter() - start_time

        print("\nExpected:", expected)

        print("Actual:", actual)

        print(
            "Execution Time:",
            round(elapsed, 2),
            "seconds"
        )

        print(
            "Status:",
            "PASSED" if passed else "FAILED"
        )

        return passed

    except Exception as error:

        print("\nError Type:", type(error).__name__)

        print("Error:", str(error))

        print("Status: FAILED")

        return False


def run_live_tests():

    total_start = perf_counter()

    passed = 0

    failed = 0

    failed_questions = []

    for index, test_case in enumerate(TEST_CASES):

        print(
            f"\nTEST {index + 1}/{len(TEST_CASES)}"
        )

        result = run_test(test_case)

        if result:

            passed += 1

        else:

            failed += 1

            failed_questions.append(
                test_case["question"]
            )

        # Allow time between Gemini requests

        if index < len(TEST_CASES) - 1:

            time.sleep(12)

    total = len(TEST_CASES)

    accuracy = passed / total * 100

    elapsed = perf_counter() - total_start

    print("\n" + "=" * 70)

    print("LIVE INTEGRATION TEST SUMMARY")

    print("=" * 70)

    print("Total Questions:", total)

    print("Passed:", passed)

    print("Failed:", failed)

    print(
        "Integration Success Rate:",
        round(accuracy, 2),
        "%"
    )

    print(
        "Total Execution Time:",
        round(elapsed, 2),
        "seconds"
    )

    if failed_questions:

        print("\n--- FAILED QUESTIONS ---")

        for question in failed_questions:

            print("-", question)

    print("\n--- LLM USAGE ---")

    print(llm_service.get_usage_summary())

    print("\n--- RATE LIMIT SUMMARY ---")

    print(llm_service.get_rate_limit_summary())

    print("\nFinal Status:")

    if accuracy >= 85:

        print("PASSED")

    else:

        print("FAILED")

        raise SystemExit(1)


if __name__ == "__main__":

    run_live_tests()