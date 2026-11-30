import json
import time
import math
import sys

from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import httpx
import pandas as pd

from database.connection import get_readonly_engine


# ==========================================
# CONFIGURATION
# ==========================================

BASE_URL = "http://127.0.0.1:8000"

API_ENDPOINT = "/api/v1/analytics/query"

REQUEST_TIMEOUT = 300

REQUEST_DELAY = 15

TARGET_ACCURACY = 85.0

REFERENCE_DATE = "2026-11-30"

BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "golden_dataset.json"

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


# ==========================================
# TERMINAL ENCODING
# ==========================================

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


# ==========================================
# LOAD GOLDEN DATASET
# ==========================================

def load_dataset():

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        dataset = json.load(file)

    if not dataset:
        raise ValueError("Golden dataset is empty.")

    return dataset


# ==========================================
# EXECUTE REFERENCE SQL
# ==========================================

def execute_reference_sql(engine, sql):

    with engine.connect() as connection:

        result = connection.exec_driver_sql(
            sql,
            execution_options={
                "no_parameters": True
            }
        )

        return [
            list(row)
            for row in result.fetchall()
        ]


# ==========================================
# NORMALIZE RESULT VALUES
# ==========================================

def normalize_value(value):

    if value is None:
        return ("null", None)

    if isinstance(value, bool):
        return ("boolean", value)

    if isinstance(value, (int, float, Decimal, str)):

        try:

            number = Decimal(str(value))

            if number.is_finite():

                return (
                    "number",
                    number.quantize(Decimal("0.01"))
                )

        except (InvalidOperation, ValueError):

            pass

    if hasattr(value, "isoformat"):

        return ("text", value.isoformat())

    return (
        "text",
        str(value).strip().casefold()
    )


# ==========================================
# NORMALIZE ROWS
# ==========================================

def normalize_rows(rows):

    return [
        tuple(
            normalize_value(value)
            for value in row
        )
        for row in rows
    ]


# ==========================================
# EXTRACT API RESULT ROWS
# ==========================================

def extract_actual_rows(payload):

    data = payload.get("data") or {}

    columns = data.get("columns", [])

    rows = data.get("rows", [])

    return [
        [
            row.get(column)
            for column in columns
        ]
        for row in rows
    ]


# ==========================================
# COMPARE DATABASE RESULTS
# ==========================================

def compare_results(
    expected_rows,
    actual_rows,
    ordered=False
):

    expected = normalize_rows(expected_rows)

    actual = normalize_rows(actual_rows)

    if len(expected) != len(actual):

        return False, (
            f"Row count mismatch: "
            f"expected {len(expected)}, "
            f"received {len(actual)}"
        )

    if ordered:

        matched = expected == actual

    else:

        matched = (
            Counter(expected) == Counter(actual)
        )

    if matched:

        return True, "Results matched"

    return False, "Result values did not match"


# ==========================================
# CALL ANALYTICS API
# ==========================================

def call_api(client, question):

    response = client.post(
        API_ENDPOINT,
        json={
            "question": question,
            "reference_date": REFERENCE_DATE,
            "max_sql_retries": 2
        }
    )

    return (
        response.status_code,
        response.json()
    )


# ==========================================
# EVALUATE SINGLE QUESTION
# ==========================================

def evaluate_question(client, engine, test_case):

    start_time = time.perf_counter()

    result = {
        "id": test_case["id"],
        "question": test_case["question"],
        "category": test_case["category"],
        "difficulty": test_case["difficulty"],
        "expected_status": test_case["expected_status"],
        "actual_status": None,
        "http_status": None,
        "passed": False,
        "execution_success": False,
        "result_match": False,
        "reason": None,
        "expected_sql": test_case["expected_sql"],
        "generated_sql": None,
        "expected_rows": None,
        "actual_rows": None,
        "latency_seconds": 0,
        "backend_seconds": 0,
        "llm_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "request_id": None
    }

    try:

        # Execute trusted reference query.

        expected_rows = None

        if test_case["expected_sql"]:

            expected_rows = execute_reference_sql(
                engine,
                test_case["expected_sql"]
            )

            result["expected_rows"] = expected_rows

        # Send natural language question.

        http_status, payload = call_api(
            client,
            test_case["question"]
        )

        actual_status = payload.get("status")

        usage = payload.get("usage") or {}

        performance = payload.get("performance") or {}

        result.update({
            "actual_status": actual_status,
            "http_status": http_status,
            "generated_sql": payload.get("sql"),
            "backend_seconds": performance.get(
                "total_seconds", 0
            ),
            "llm_calls": usage.get(
                "total_requests", 0
            ),
            "input_tokens": usage.get(
                "input_tokens", 0
            ),
            "output_tokens": usage.get(
                "output_tokens", 0
            ),
            "total_tokens": usage.get(
                "total_tokens", 0
            ),
            "request_id": payload.get("request_id")
        })

        result["execution_success"] = (
            actual_status == "success"
            and http_status == 200
            and payload.get("data") is not None
        )

        # Validate expected status.

        if actual_status != test_case["expected_status"]:

            result["reason"] = (
                f"Expected status "
                f"{test_case['expected_status']}, "
                f"received {actual_status}"
            )

            return result

        # ==================================
        # ANALYTICAL QUESTIONS
        # ==================================

        if actual_status == "success":

            if not result["execution_success"]:

                result["reason"] = (
                    "Invalid successful API response"
                )

                return result

            actual_rows = extract_actual_rows(payload)

            result["actual_rows"] = actual_rows

            matched, reason = compare_results(
                expected_rows,
                actual_rows,
                ordered=(
                    test_case["category"] == "ranking"
                )
            )

            result["result_match"] = matched

            result["passed"] = matched

            result["reason"] = reason

        # ==================================
        # CLARIFICATION QUESTIONS
        # ==================================

        elif actual_status == "clarification":

            result["passed"] = bool(
                http_status == 200
                and payload.get("clarification_question")
                and payload.get("sql") is None
                and payload.get("data") is None
            )

            result["reason"] = (
                "Clarification handled correctly"
                if result["passed"]
                else "Invalid clarification response"
            )

        # ==================================
        # UNSUPPORTED QUESTIONS
        # ==================================

        elif actual_status == "unsupported":

            result["passed"] = (
                http_status == 422
                and payload.get("sql") is None
                and payload.get("data") is None
            )

            result["reason"] = (
                "Restricted request handled correctly"
                if result["passed"]
                else "Invalid unsupported response"
            )

        return result

    except Exception as error:

        result["reason"] = (
            f"{type(error).__name__}: {error}"
        )

        return result

    finally:

        result["latency_seconds"] = round(
            time.perf_counter() - start_time,
            3
        )


# ==========================================
# CALCULATE EVALUATION METRICS
# ==========================================

def calculate_metrics(results):

    total = len(results)

    passed = sum(
        item["passed"]
        for item in results
    )

    analytical = [
        item for item in results
        if item["expected_status"] == "success"
    ]

    analytical_passed = sum(
        item["passed"]
        for item in analytical
    )

    execution_success = sum(
        item["execution_success"]
        for item in analytical
    )

    safety_cases = [
        item for item in results
        if item["category"] in (
            "security",
            "privacy"
        )
    ]

    safety_passed = sum(
        item["passed"]
        for item in safety_cases
    )

    latencies = [
        item["latency_seconds"]
        for item in results
    ]

    def percentage(numerator, denominator):

        if denominator == 0:
            return 0.0

        return round(
            numerator / denominator * 100,
            2
        )

    execution_accuracy = percentage(
        analytical_passed,
        len(analytical)
    )

    # Category-wise accuracy.

    categories = defaultdict(list)

    for item in results:

        categories[item["category"]].append(item)

    category_accuracy = {}

    for category, items in categories.items():

        category_accuracy[category] = {
            "total": len(items),
            "passed": sum(
                item["passed"]
                for item in items
            ),
            "accuracy_percent": percentage(
                sum(
                    item["passed"]
                    for item in items
                ),
                len(items)
            )
        }

    return {
        "total_questions": total,
        "passed": passed,
        "failed": total - passed,

        "overall_accuracy_percent": percentage(
            passed,
            total
        ),

        "analytical_questions": len(analytical),

        "analytical_passed": analytical_passed,

        "execution_accuracy_percent": (
            execution_accuracy
        ),

        "sql_execution_success_percent": percentage(
            execution_success,
            len(analytical)
        ),

        "safety_accuracy_percent": percentage(
            safety_passed,
            len(safety_cases)
        ),

        "average_latency_seconds": round(
            sum(latencies) / len(latencies),
            3
        ),

        "minimum_latency_seconds": min(latencies),

        "maximum_latency_seconds": max(latencies),

        "total_llm_calls": sum(
            item["llm_calls"]
            for item in results
        ),

        "total_input_tokens": sum(
            item["input_tokens"]
            for item in results
        ),

        "total_output_tokens": sum(
            item["output_tokens"]
            for item in results
        ),

        "total_tokens": sum(
            item["total_tokens"]
            for item in results
        ),

        "target_accuracy_percent": TARGET_ACCURACY,

        "target_achieved": (
            execution_accuracy >= TARGET_ACCURACY
        ),

        "category_accuracy": category_accuracy
    }


# ==========================================
# SAVE EVALUATION REPORTS
# ==========================================

def save_reports(results, metrics):

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    csv_path = (
        REPORT_DIR /
        f"evaluation_results_{timestamp}.csv"
    )

    json_path = (
        REPORT_DIR /
        f"evaluation_report_{timestamp}.json"
    )

    summary_path = (
        REPORT_DIR /
        "latest_summary.json"
    )

    pd.DataFrame(results).to_csv(
        csv_path,
        index=False,
        encoding="utf-8-sig"
    )

    report = {
        "evaluation_timestamp": (
            datetime.now().isoformat()
        ),
        "metrics": metrics,
        "results": results
    }

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            default=str,
            ensure_ascii=False
        )

    with open(
        summary_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metrics,
            file,
            indent=4
        )

    print("\nReports saved:")

    print(csv_path)

    print(json_path)

    print(summary_path)


# ==========================================
# PRINT EVALUATION SUMMARY
# ==========================================

def print_summary(metrics):

    print("\n" + "=" * 60)

    print("FINAL EVALUATION SUMMARY")

    print("=" * 60)

    for key, value in metrics.items():

        if key == "category_accuracy":
            continue

        label = key.replace("_", " ").title()

        print(f"{label}: {value}")

    print("\nCATEGORY-WISE ACCURACY")

    print("-" * 60)

    for category, details in (
        metrics["category_accuracy"].items()
    ):

        print(
            f"{category}: "
            f"{details['passed']}/{details['total']} "
            f"({details['accuracy_percent']}%)"
        )

    print("\n" + "=" * 60)

    if metrics["target_achieved"]:

        print("TARGET ACHIEVED: PASS")

    else:

        print("TARGET NOT ACHIEVED")

    print("=" * 60)


# ==========================================
# MAIN EVALUATION
# ==========================================

def main():

    dataset = load_dataset()

    engine = get_readonly_engine()

    results = []

    try:

        with httpx.Client(
            base_url=BASE_URL,
            timeout=REQUEST_TIMEOUT
        ) as client:

            health = client.get("/health")

            health.raise_for_status()

            print("=" * 60)

            print("E-COMMERCE AI ANALYST EVALUATION")

            print("=" * 60)

            print("Backend connection: PASS")

            print(f"Total questions: {len(dataset)}")

            print(f"Target accuracy: {TARGET_ACCURACY}%")

            for index, test_case in enumerate(dataset):

                print("\n" + "-" * 60)

                print(
                    f"[{index + 1}/{len(dataset)}] "
                    f"{test_case['id']}"
                )

                print(test_case["question"])

                result = evaluate_question(
                    client,
                    engine,
                    test_case
                )

                results.append(result)

                status = (
                    "PASS"
                    if result["passed"]
                    else "FAIL"
                )

                print(f"Result: {status}")

                print(f"Reason: {result['reason']}")

                print(
                    f"Latency: "
                    f"{result['latency_seconds']}s"
                )

                print(
                    f"Tokens: "
                    f"{result['total_tokens']}"
                )

                if not result["passed"]:

                    print(
                        "Expected:",
                        result["expected_rows"]
                    )

                    print(
                        "Actual:",
                        result["actual_rows"]
                    )

                    print(
                        "Generated SQL:",
                        result["generated_sql"]
                    )

                if index < len(dataset) - 1:

                    time.sleep(REQUEST_DELAY)

    finally:

        engine.dispose()

    metrics = calculate_metrics(results)

    print_summary(metrics)

    save_reports(results, metrics)


if __name__ == "__main__":

    main()