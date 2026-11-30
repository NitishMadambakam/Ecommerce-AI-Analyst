import sys
import time

from datetime import date
from time import perf_counter

from workflow.graph_service import graph_service

from core.llm_service import llm_service

from tests.test_pipeline_live import (
    get_test_cases,
    print_response,
    validate_response
)


# ==========================================
# UTF-8 SUPPORT
# ==========================================

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


# ==========================================
# CONFIGURATION
# ==========================================

REFERENCE_DATE = date(2026, 11, 28)

REQUEST_DELAY = 15

MAX_SQL_RETRIES = 2


# ==========================================
# PRINT SECTION
# ==========================================

def print_section(title):

    print("\n" + "=" * 70)

    print(title)

    print("=" * 70)


# ==========================================
# MAIN
# ==========================================

def main():

    test_cases = get_test_cases()

    results = []

    suite_start = perf_counter()

    print_section(
        "LANGGRAPH MULTIPLE-QUESTION LIVE TESTING"
    )

    print("Total Test Cases:", len(test_cases))

    print("Reference Date:", REFERENCE_DATE)

    print("Maximum SQL Retries:", MAX_SQL_RETRIES)

    print("Request Delay:", REQUEST_DELAY, "seconds")

    # ==========================================
    # EXECUTE ALL TEST CASES
    # ==========================================

    for index, test_case in enumerate(
        test_cases,
        start=1
    ):

        question = test_case["question"]

        print_section(
            f"TEST {index}/{len(test_cases)}"
        )

        print("Question:", question)

        test_start = perf_counter()

        response = None

        try:

            response = graph_service.run(
                question=question,
                reference_date=REFERENCE_DATE,
                max_sql_retries=MAX_SQL_RETRIES
            )

            print_response(response)

            validate_response(
                response,
                test_case
            )

            passed = True

            error_message = None

            print("\nTEST STATUS: PASSED")

        except Exception as error:

            passed = False

            error_message = str(error)

            print("\nTEST STATUS: FAILED")

            print("Reason:", error_message)

        elapsed = round(
            perf_counter() - test_start,
            4
        )

        results.append({
            "test_number": index,
            "question": question,
            "passed": passed,
            "status": (
                response.status
                if response is not None
                else "error"
            ),
            "response_time": elapsed,
            "tokens": (
                response.usage.total_tokens
                if response is not None
                else 0
            ),
            "error": error_message
        })

        # Avoid unnecessary delay after last test.

        if index < len(test_cases):

            print(
                f"\nWaiting {REQUEST_DELAY} seconds "
                "before next test..."
            )

            time.sleep(REQUEST_DELAY)

    # ==========================================
    # FINAL SUMMARY
    # ==========================================

    passed_count = sum(
        result["passed"]
        for result in results
    )

    failed_count = (
        len(results) - passed_count
    )

    total_response_time = sum(
        result["response_time"]
        for result in results
    )

    total_tokens = sum(
        result["tokens"]
        for result in results
    )

    success_rate = (
        passed_count / len(results) * 100
    )

    print_section("INDIVIDUAL TEST RESULTS")

    for result in results:

        status = (
            "PASSED"
            if result["passed"]
            else "FAILED"
        )

        print(
            f"\nTest {result['test_number']}: "
            f"{status}"
        )

        print("Question:", result["question"])

        print("Workflow Status:", result["status"])

        print(
            "Response Time:",
            result["response_time"],
            "seconds"
        )

        print("Tokens:", result["tokens"])

        if result["error"]:

            print("Error:", result["error"])

    print_section("FINAL TEST SUMMARY")

    print("Total Tests:", len(results))

    print("Passed:", passed_count)

    print("Failed:", failed_count)

    print("Success Rate:", f"{success_rate:.2f}%")

    print(
        "Average Response Time:",
        round(
            total_response_time / len(results),
            4
        ),
        "seconds"
    )

    print("Total Tokens:", total_tokens)

    print(
        "Total Suite Duration:",
        round(
            perf_counter() - suite_start,
            2
        ),
        "seconds"
    )

    # ==========================================
    # LLM USAGE SUMMARY
    # ==========================================

    print_section("LLM USAGE SUMMARY")

    usage_summary = (
        llm_service.get_usage_summary()
    )

    for key, value in usage_summary.items():

        print(f"{key}: {value}")

    # ==========================================
    # RATE LIMIT SUMMARY
    # ==========================================

    print_section("RATE LIMIT SUMMARY")

    rate_limit_summary = (
        llm_service.get_rate_limit_summary()
    )

    for key, value in rate_limit_summary.items():

        print(f"{key}: {value}")

    # ==========================================
    # FINAL ASSERTION
    # ==========================================

    assert failed_count == 0, (
        f"{failed_count} live integration tests failed."
    )

    print("\nALL LIVE INTEGRATION TESTS PASSED")


if __name__ == "__main__":

    main()