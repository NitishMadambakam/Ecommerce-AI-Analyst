from datetime import date
from time import sleep, perf_counter

import sqlglot

from sqlglot import exp

from agents.sql_writer_agent import sql_writer_agent

from core.agent_schemas import QueryPlan
from core.llm_service import llm_service


TEST_CASES = [

    # 1. SINGLE KPI

    {
        "question": "What are the total orders?",

        "plan": QueryPlan(
            intent="aggregation",
            metrics=["total_orders"],
            required_tables=["orders"]
        ),

        "expected_tables": ["orders"],
        "required_keywords": ["COUNT", "DISTINCT"],
        "forbidden_keywords": ["Delivered", "Cancelled"]
    },

    # 2. REVENUE WITH DATE FILTER

    {
        "question": "Total revenue in October 2026",

        "plan": QueryPlan(
            intent="aggregation",
            metrics=["revenue"],
            required_tables=["orders", "order_items"],
            start_date=date(2026, 10, 1),
            end_date=date(2026, 11, 1)
        ),

        "expected_tables": ["orders", "order_items"],

        "required_keywords": [
            "SUM",
            "quantity",
            "unit_price",
            "discount_percent",
            "Delivered",
            "2026-10-01",
            "2026-11-01"
        ]
    },

    # 3. MULTIPLE METRICS

    {
        "question": "Show revenue and gross profit",

        "plan": QueryPlan(
            intent="aggregation",
            metrics=["revenue", "gross_profit"],
            required_tables=["orders", "order_items"]
        ),

        "expected_tables": ["orders", "order_items"],

        "required_keywords": [
            "SUM",
            "quantity",
            "unit_price",
            "cost_price",
            "discount_percent",
            "Delivered"
        ]
    },

    # 4. TOP N RANKING

    {
        "question": "Top 5 categories by revenue",

        "plan": QueryPlan(
            intent="ranking",
            metrics=["revenue"],
            required_tables=[
                "orders",
                "order_items",
                "products",
                "categories"
            ],
            dimensions=["categories.category_name"],
            limit=5,
            sort_order="DESC"
        ),

        "expected_tables": [
            "orders",
            "order_items",
            "products",
            "categories"
        ],

        "required_keywords": [
            "category_name",
            "GROUP BY",
            "ORDER BY",
            "Delivered",
            "discount_percent"
        ],

        "expected_limit": 5,
        "expected_sort": "DESC"
    },

    # 5. BOTTOM N RANKING

    {
        "question": "Bottom 3 sellers by revenue",

        "plan": QueryPlan(
            intent="ranking",
            metrics=["revenue"],
            required_tables=[
                "orders",
                "order_items",
                "products",
                "sellers"
            ],
            dimensions=["sellers.seller_name"],
            limit=3,
            sort_order="ASC"
        ),

        "expected_tables": [
            "orders",
            "order_items",
            "products",
            "sellers"
        ],

        "required_keywords": [
            "seller_name",
            "GROUP BY",
            "ORDER BY",
            "Delivered",
            "discount_percent"
        ],

        "expected_limit": 3,
        "expected_sort": "ASC"
    },

    # 6. MONTHLY TREND

    {
        "question": "Monthly revenue in 2025",

        "plan": QueryPlan(
            intent="trend",
            metrics=["revenue"],
            required_tables=["orders", "order_items"],
            dimensions=["month"],
            start_date=date(2025, 1, 1),
            end_date=date(2026, 1, 1),
            sort_order="ASC"
        ),

        "expected_tables": ["orders", "order_items"],

        "required_keywords": [
            "GROUP BY",
            "ORDER BY",
            "2025-01-01",
            "2026-01-01",
            "Delivered",
            "discount_percent"
        ],

        "expected_sort": "ASC"
    },

    # 7. DIFFERENT METRIC FILTERS

    {
        "question": "Show total orders and delivered orders",

        "plan": QueryPlan(
            intent="aggregation",
            metrics=["total_orders", "delivered_orders"],
            required_tables=["orders"]
        ),

        "expected_tables": ["orders"],

        "required_keywords": [
            "COUNT",
            "DISTINCT",
            "Delivered"
        ]
    },

    # 8. DETAIL QUERY

    {
        "question": "Show product names and unit prices",

        "plan": QueryPlan(
            intent="detail",
            required_tables=["products"],
            dimensions=[
                "products.product_name",
                "products.unit_price"
            ]
        ),

        "expected_tables": ["products"],

        "required_keywords": [
            "product_name",
            "unit_price"
        ],

        "forbidden_keywords": [
            "GROUP BY",
            "SUM(",
            "COUNT("
        ]
    },

    # 9. PERCENTAGE METRIC

    {
        "question": "What is the cancellation rate?",

        "plan": QueryPlan(
            intent="aggregation",
            metrics=["cancellation_rate"],
            required_tables=["orders"]
        ),

        "expected_tables": ["orders"],

        "required_keywords": [
            "COUNT",
            "DISTINCT",
            "Cancelled",
            "NULLIF"
        ]
    },

    # 10. COMPLEX METRIC

    {
        "question": "What is the net revenue?",

        "plan": QueryPlan(
            intent="aggregation",
            metrics=["net_revenue"],
            required_tables=[
                "orders",
                "order_items",
                "returns"
            ]
        ),

        "expected_tables": [
            "orders",
            "order_items",
            "returns"
        ],

        "required_keywords": [
            "SUM",
            "Delivered",
            "Completed",
            "refund_amount",
            "discount_percent"
        ]
    }
]

def evaluate_sql(result, test_case):

    errors = []

    sql = result.sql

    normalized_sql = " ".join(
        sql.upper().split()
    )

    # ==========================================
    # 1. PARSE SQL
    # ==========================================

    try:

        query = sqlglot.parse_one(
            sql,
            read="mysql"
        )

    except sqlglot.errors.SqlglotError:

        return ["Invalid SQL syntax."]

    if not isinstance(query, exp.Query):

        errors.append(
            "Generated SQL is not a SELECT query."
        )

    # ==========================================
    # 2. VALIDATE TABLES
    # ==========================================

    expected_tables = set(
        test_case["expected_tables"]
    )

    actual_tables = set(
        result.tables_used
    )

    if actual_tables != expected_tables:

        errors.append(
            f"Expected tables: {sorted(expected_tables)}; "
            f"Actual tables: {sorted(actual_tables)}"
        )

    # ==========================================
    # 3. REQUIRED KEYWORDS
    # ==========================================

    for keyword in test_case.get(
        "required_keywords", []
    ):

        if keyword.upper() not in normalized_sql:

            errors.append(
                f"Missing required keyword: {keyword}"
            )

    # ==========================================
    # 4. FORBIDDEN KEYWORDS
    # ==========================================

    for keyword in test_case.get(
        "forbidden_keywords", []
    ):

        if keyword.upper() in normalized_sql:

            errors.append(
                f"Unexpected keyword: {keyword}"
            )

    # ==========================================
    # 5. VALIDATE LIMIT
    # ==========================================

    expected_limit = test_case.get(
        "expected_limit"
    )

    if expected_limit is not None:

        limit = query.args.get("limit")

        if limit is None:

            errors.append("Missing LIMIT clause.")

        else:

            value = limit.expression

            if (
                not isinstance(value, exp.Literal)
                or not value.is_int
                or int(value.this) != expected_limit
            ):

                errors.append(
                    f"Expected LIMIT {expected_limit}."
                )

    # ==========================================
    # 6. VALIDATE SORT DIRECTION
    # ==========================================

    expected_sort = test_case.get(
        "expected_sort"
    )

    if expected_sort is not None:

        order = query.args.get("order")

        if order is None or not order.expressions:

            errors.append("Missing ORDER BY clause.")

        else:

            first_sort = order.expressions[0]

            actual_sort = (
                "DESC"
                if first_sort.args.get("desc")
                else "ASC"
            )

            if actual_sort != expected_sort:

                errors.append(
                    f"Expected sorting: {expected_sort}; "
                    f"Actual sorting: {actual_sort}"
                )

    return errors

def run_live_tests():

    print("\n===== SQL WRITER LIVE TEST =====\n")

    passed = 0
    failed = 0

    failed_questions = []

    start_time = perf_counter()

    for index, test_case in enumerate(
        TEST_CASES,
        start=1
    ):

        question = test_case["question"]

        print("\n" + "=" * 70)

        print(f"TEST {index}/{len(TEST_CASES)}")

        print(f"Question: {question}")

        print("=" * 70)

        try:

            request_start = perf_counter()

            result = sql_writer_agent.generate(
                question=question,
                plan=test_case["plan"]
            )

            latency = (
                perf_counter() - request_start
            )

            print("\nGenerated SQL:\n")

            print(result.sql)

            print("\nExplanation:")

            print(result.explanation)

            print(f"\nTables Used: {result.tables_used}")

            print(f"Assumptions: {result.assumptions}")

            print(f"Latency: {latency:.2f} seconds")

            errors = evaluate_sql(
                result,
                test_case
            )

            if errors:

                failed += 1

                failed_questions.append(
                    (question, errors)
                )

                print("\nResult: FAIL")

                for error in errors:

                    print(f" - {error}")

            else:

                passed += 1

                print("\nResult: PASS")

        except Exception as error:

            failed += 1

            message = str(error)

            failed_questions.append(
                (question, [message])
            )

            print(f"\nResult: ERROR")

            print(f"Error Type: {type(error).__name__}")

            print(f"Error: {message}")

        # Avoid sending requests too quickly.

        if index < len(TEST_CASES):

            sleep(6)

    elapsed = perf_counter() - start_time

    accuracy = (
        passed / len(TEST_CASES)
    ) * 100

    print("\n" + "=" * 70)

    print("SQL WRITER LIVE TEST SUMMARY")

    print("=" * 70)

    print(f"Total Questions: {len(TEST_CASES)}")

    print(f"Passed: {passed}")

    print(f"Failed: {failed}")

    print(f"Preliminary Accuracy: {accuracy:.2f}%")

    print(f"Total Execution Time: {elapsed:.2f} seconds")

    if failed_questions:

        print("\n===== FAILED QUESTIONS =====")

        for question, errors in failed_questions:

            print(f"\nQuestion: {question}")

            for error in errors:

                print(f" - {error}")

    print("\n===== LLM USAGE SUMMARY =====")

    for key, value in (
        llm_service.get_usage_summary().items()
    ):

        print(f"{key}: {value}")

    print("\n===== RATE LIMIT SUMMARY =====")

    for key, value in (
        llm_service.get_rate_limit_summary().items()
    ):

        print(f"{key}: {value}")

    print("\n===== FINAL STATUS =====")

    if accuracy >= 85:

        print("PASSED")

    else:

        print("NEEDS IMPROVEMENT")


if __name__ == "__main__":

    run_live_tests()