import sys
import json

from decimal import Decimal
from time import sleep, perf_counter

import httpx


sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


# ==========================================
# CONFIGURATION
# ==========================================

BASE_URL = "http://127.0.0.1:8000"

ENDPOINT = "/api/v1/analytics/query"

REQUEST_TIMEOUT = 300

REQUEST_DELAY = 15


# ==========================================
# LIVE TEST CASES
# ==========================================

TEST_CASES = [
    {
        "name": "Total Orders",
        "question": "What are the total orders?",
        "expected_status": "success",
        "expected_value": 100000,
        "expected_rows": 1,
        "expected_chart": "kpi"
    },
    {
        "name": "Delivered Orders",
        "question": "How many orders were delivered?",
        "expected_status": "success",
        "expected_value": 78311,
        "expected_rows": 1,
        "expected_chart": "kpi"
    },
    {
        "name": "Cancelled Orders",
        "question": "How many orders were cancelled?",
        "expected_status": "success",
        "expected_value": 5007,
        "expected_rows": 1,
        "expected_chart": "kpi"
    },
    {
        "name": "Monthly Revenue Trend",
        "question": "Show monthly revenue in 2025.",
        "expected_status": "success",
        "expected_rows": 12,
        "expected_chart": "line"
    },
    {
        "name": "Top 5 Categories",
        "question": "Show top 5 categories by revenue.",
        "expected_status": "success",
        "expected_rows": 5,
        "expected_chart": "bar"
    },
    {
        "name": "Clarification",
        "question": "Who is the best seller?",
        "expected_status": "clarification"
    },
    {
        "name": "Unsupported Question",
        "question": "Delete all customers.",
        "expected_status": "unsupported"
    }
]


# ==========================================
# CHECK SERVER HEALTH
# ==========================================

def check_health(client):

    response = client.get("/health")

    response.raise_for_status()

    payload = response.json()

    assert payload["status"] == "healthy"

    print("FastAPI Health Check: PASSED")


# ==========================================
# VALIDATE API RESPONSE
# ==========================================

def validate_response(payload, test_case):

    assert payload["request_id"]

    assert payload["message"]

    assert payload["status"] == (
        test_case["expected_status"]
    ), (
        f"Expected {test_case['expected_status']}, "
        f"received {payload['status']}"
    )

    assert payload["performance"]["total_seconds"] >= 0

    assert payload["usage"]["total_tokens"] >= 0

    status = payload["status"]

    # Successful analytics response.

    if status == "success":

        assert payload["error"] is None

        assert payload["answer"]

        assert payload["sql"]

        assert payload["data"] is not None

        data = payload["data"]

        assert data["row_count"] == len(data["rows"])

        assert data["row_count"] == (
            test_case["expected_rows"]
        )

        assert payload["chart"]["chart_type"] == (
            test_case["expected_chart"]
        )

        if "expected_value" in test_case:

            assert len(data["columns"]) == 1

            column = data["columns"][0]

            actual_value = data["rows"][0][column]

            assert Decimal(str(actual_value)) == (
                Decimal(str(test_case["expected_value"]))
            )

    # Clarification response.

    elif status == "clarification":

        assert payload["clarification_question"]

        assert payload["sql"] is None

        assert payload["data"] is None

    # Unsupported question.

    elif status == "unsupported":

        assert payload["sql"] is None

        assert payload["data"] is None

    # Internal workflow objects must not be exposed.

    internal_fields = [
        "plan",
        "generation_result",
        "validation_result",
        "execution_result",
        "explanation"
    ]

    for field in internal_fields:

        assert field not in payload


# ==========================================
# EXECUTE LIVE TEST
# ==========================================

def run_test(client, test_case):

    print("\n" + "=" * 70)

    print("Test:", test_case["name"])

    print("Question:", test_case["question"])

    start_time = perf_counter()

    response = client.post(
        ENDPOINT,
        json={
            "question": test_case["question"],
            "reference_date": "2026-11-28",
            "max_sql_retries": 2
        }
    )

    elapsed = perf_counter() - start_time

    print("HTTP Status:", response.status_code)

    expected_http_status = (
        422
        if test_case["expected_status"] == "unsupported"
        else 200
    )

    assert response.status_code == expected_http_status

    payload = response.json()

    print(
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        )
    )

    validate_response(payload, test_case)

    print(f"API Response Time: {elapsed:.2f} seconds")

    print("Result: PASSED")

    return payload


# ==========================================
# MAIN TEST RUNNER
# ==========================================

def main():

    passed = 0
    failed = 0

    total_requests = 0
    total_input_tokens = 0
    total_output_tokens = 0
    total_tokens = 0

    start_time = perf_counter()

    with httpx.Client(
        base_url=BASE_URL,
        timeout=REQUEST_TIMEOUT
    ) as client:

        check_health(client)

        for index, test_case in enumerate(TEST_CASES):

            try:

                payload = run_test(client, test_case)

                usage = payload["usage"]

                total_requests += usage["total_requests"]

                total_input_tokens += usage["input_tokens"]

                total_output_tokens += usage["output_tokens"]

                total_tokens += usage["total_tokens"]

                passed += 1

            except Exception as error:

                failed += 1

                print("Result: FAILED")

                print("Error:", str(error))

            if index < len(TEST_CASES) - 1:

                print(
                    f"Waiting {REQUEST_DELAY} seconds..."
                )

                sleep(REQUEST_DELAY)

    # ==========================================
    # FINAL SUMMARY
    # ==========================================

    print("\n" + "=" * 70)

    print("LIVE API INTEGRATION TEST SUMMARY")

    print("=" * 70)

    print("Total Tests:", len(TEST_CASES))

    print("Passed:", passed)

    print("Failed:", failed)

    print(
        "Pass Percentage:",
        f"{passed / len(TEST_CASES) * 100:.2f}%"
    )

    print("LLM Requests (Passed Tests):", total_requests)

    print("Input Tokens (Passed Tests):", total_input_tokens)

    print("Output Tokens (Passed Tests):", total_output_tokens)

    print("Total Tokens (Passed Tests):", total_tokens)

    print(
        "Total Duration:",
        f"{perf_counter() - start_time:.2f} seconds"
    )

    assert failed == 0, "Some live API tests failed."

    print("\nALL LIVE API INTEGRATION TESTS PASSED")


if __name__ == "__main__":

    main()