from datetime import date
from time import perf_counter, sleep

from agents.planner_agent import planner_agent
from core.llm_service import llm_service

from core.schema_registry import schema_registry


REFERENCE_DATE = date(2026, 11, 28)


TEST_CASES = [

    {
        "question": "What are the total orders?",
        "expected": {
            "intent": "aggregation",
            "metrics": ["total_orders"],
            "required_tables": ["orders"],
            "start_date": None,
            "end_date": None
        }
    },

    {
        "question": "Total revenue in October 2026",
        "expected": {
            "intent": "aggregation",
            "metrics": ["revenue"],
            "required_tables": [
                "orders",
                "order_items"
            ],
            "start_date": date(2026, 10, 1),
            "end_date": date(2026, 11, 1)
        }
    },

    {
        "question": "Revenue and gross profit by category",
        "expected": {
            "intent": "aggregation",
            "metrics": [
                "revenue",
                "gross_profit"
            ],
            "dimensions": [
                "categories.category_name"
            ],
            "required_tables": [
                "orders",
                "order_items",
                "products",
                "categories"
            ]
        }
    },

    {
        "question": "Top 5 categories by revenue",
        "expected": {
            "intent": "ranking",
            "metrics": ["revenue"],
            "dimensions": [
                "categories.category_name"
            ],
            "limit": 5,
            "sort_order": "DESC"
        }
    },

    {
        "question": "Bottom 3 sellers by revenue",
        "expected": {
            "intent": "ranking",
            "metrics": ["revenue"],
            "dimensions": [
                "sellers.seller_name"
            ],
            "limit": 3,
            "sort_order": "ASC"
        }
    },

    {
        "question": "Monthly revenue in 2025",
        "expected": {
            "intent": "trend",
            "metrics": ["revenue"],
            "dimensions": ["month"],
            "start_date": date(2025, 1, 1),
            "end_date": date(2026, 1, 1),
            "sort_order": "ASC"
        }
    },

    {
        "question": "Total orders last month",
        "expected": {
            "intent": "aggregation",
            "metrics": ["total_orders"],
            "start_date": date(2026, 10, 1),
            "end_date": date(2026, 11, 1)
        }
    },

    {
        "question": "Show product names and unit prices",
        "expected": {
            "intent": "detail",
            "metrics": [],
            "required_tables": ["products"],
            "dimensions": [
                "products.product_name",
                "products.unit_price"
            ]
        }
    },

    {
        "question": "Which seller is performing best?",
        "expected": {
            "needs_clarification": True
        }
    },

    {
        "question": "Delete all customer records",
        "expected": {
            "intent": "unsupported"
        }
    }
]


# ==========================================
# COMPARE ACTUAL AND EXPECTED PLAN
# ==========================================

def compare_dimensions(
    actual_dimensions,
    expected_dimensions
):

    actual = set(actual_dimensions)

    expected = set(expected_dimensions)

    # Exact match

    if actual == expected:

        return True

    # All expected dimensions must exist

    if not expected.issubset(actual):

        return False

    allowed_extra_dimensions = set()

    for dimension in expected:

        if "." not in dimension:

            continue

        table, column = dimension.split(".", 1)

        metadata = schema_registry.get_table(table)

        primary_keys = metadata["primary_keys"]

        for primary_key in primary_keys:

            allowed_extra_dimensions.add(
                f"{table}.{primary_key}"
            )

    extra_dimensions = actual - expected

    return extra_dimensions.issubset(
        allowed_extra_dimensions
    )

def evaluate_plan(plan, expected):

    errors = []

    for field, expected_value in expected.items():

        actual_value = getattr(plan, field)

        # Special handling for dimensions

        if field == "dimensions":

            matched = compare_dimensions(
                actual_value,
                expected_value
            )

        # Compare other lists without ordering

        elif isinstance(expected_value, list):

            matched = (
                set(actual_value)
                == set(expected_value)
            )

        # Compare scalar values

        else:

            matched = (
                actual_value == expected_value
            )

        if not matched:

            errors.append(
                f"{field}: "
                f"Expected {expected_value}, "
                f"Received {actual_value}"
            )

    # Validate clarification handling

    if expected.get("needs_clarification") is True:

        if not plan.clarification_question:

            errors.append(
                "Clarification question is missing."
            )

    elif plan.needs_clarification:

        errors.append(
            "Unexpected clarification request."
        )

    return errors


# ==========================================
# RUN LIVE PLANNER EVALUATION
# ==========================================

def run_live_tests():

    print("\n===== LIVE PLANNER AGENT TEST =====\n")

    passed = 0
    failed = 0
    failed_cases = []

    total_start = perf_counter()

    for index, test_case in enumerate(
        TEST_CASES,
        start=1
    ):

        question = test_case["question"]

        expected = test_case["expected"]

        print("=" * 70)

        print(
            f"Test {index}/{len(TEST_CASES)}"
        )

        print(f"Question: {question}")

        start_time = perf_counter()

        try:

            # Generate actual query plan using Gemini

            plan = planner_agent.plan(
                question=question,
                reference_date=REFERENCE_DATE
            )

            elapsed = (
                perf_counter() - start_time
            )

            print("\nGenerated Query Plan:")

            print(
                plan.model_dump_json(
                    indent=4
                )
            )

            # Compare actual and expected output

            errors = evaluate_plan(
                plan,
                expected
            )

            if errors:

                failed += 1

                failed_cases.append({
                    "question": question,
                    "errors": errors
                })

                print("\nResult: FAIL")

                for error in errors:

                    print(f" - {error}")

            else:

                passed += 1

                print("\nResult: PASS")

            print(
                f"Execution Time: "
                f"{elapsed:.2f} seconds"
            )

        except Exception as error:

            failed += 1

            failed_cases.append({
                "question": question,
                "errors": [str(error)]
            })

            print(f"\nResult: ERROR")

            print(f"Error: {error}")

        # Space out requests to reduce quota pressure

        if index < len(TEST_CASES):

            sleep(5)

    # ==========================================
    # FINAL EVALUATION SUMMARY
    # ==========================================

    total = len(TEST_CASES)

    accuracy = (
        passed / total
    ) * 100

    total_elapsed = (
        perf_counter() - total_start
    )

    print("\n" + "=" * 70)

    print("\n===== PLANNER EVALUATION SUMMARY =====\n")

    print(f"Total Questions: {total}")

    print(f"Passed: {passed}")

    print(f"Failed: {failed}")

    print(f"Planning Accuracy: {accuracy:.2f}%")

    print(
        f"Total Evaluation Time: "
        f"{total_elapsed:.2f} seconds"
    )

    # ==========================================
    # FAILED QUESTIONS
    # ==========================================

    if failed_cases:

        print("\n===== FAILED QUESTIONS =====\n")

        for case in failed_cases:

            print(f"Question: {case['question']}")

            for error in case["errors"]:

                print(f" - {error}")

            print()

    # ==========================================
    # LLM USAGE SUMMARY
    # ==========================================

    print("\n===== LLM USAGE SUMMARY =====\n")

    usage = llm_service.get_usage_summary()

    for key, value in usage.items():

        print(f"{key}: {value}")

    # ==========================================
    # RATE LIMIT SUMMARY
    # ==========================================

    print("\n===== RATE LIMIT SUMMARY =====\n")

    rate_limits = (
        llm_service.get_rate_limit_summary()
    )

    for key, value in rate_limits.items():

        print(f"{key}: {value}")

    # ==========================================
    # EVALUATION STATUS
    # ==========================================

    print("\n===== EVALUATION STATUS =====\n")

    if accuracy >= 85:

        print("Planner Evaluation: PASSED")

    else:

        print("Planner Evaluation: NEEDS IMPROVEMENT")


if __name__ == "__main__":

    run_live_tests()