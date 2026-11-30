import sys
import json

from datetime import date

from workflow.graph_service import graph_service

from core.llm_service import llm_service


# ==========================================
# UTF-8 CONSOLE SUPPORT
# ==========================================

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


# ==========================================
# CONFIGURATION
# ==========================================

REFERENCE_DATE = date(2026, 11, 28)


# ==========================================
# PRINT SECTION
# ==========================================

def print_section(title):

    print("\n" + "=" * 60)

    print(title)

    print("=" * 60)


# ==========================================
# PRINT RESPONSE
# ==========================================

def print_response(response):

    print_section("WORKFLOW RESPONSE")

    print("Request ID:", response.request_id)

    print("Question:", response.question)

    print("Status:", response.status)

    print("Current Stage:", response.current_stage)

    print("Message:", response.message)

    # ==========================================
    # QUERY PLAN
    # ==========================================

    if response.plan:

        print_section("1. QUERY PLAN")

        print(
            response.plan.model_dump_json(
                indent=2
            )
        )

    # ==========================================
    # GENERATED SQL
    # ==========================================

    if response.generation_result:

        print_section("2. GENERATED SQL")

        print(response.generation_result.sql)

        print(
            "\nExplanation:",
            response.generation_result.explanation
        )

        print(
            "Tables Used:",
            response.generation_result.tables_used
        )

    # ==========================================
    # SQL VALIDATION
    # ==========================================

    if response.validation_result:

        print_section("3. SQL VALIDATION")

        print(
            response.validation_result.model_dump_json(
                indent=2
            )
        )

    # ==========================================
    # QUERY EXECUTION
    # ==========================================

    if response.execution_result:

        print_section("4. QUERY EXECUTION")

        print(
            "Success:",
            response.execution_result.success
        )

        print(
            "Columns:",
            response.execution_result.columns
        )

        print(
            "Row Count:",
            response.execution_result.row_count
        )

        print(
            "Execution Time:",
            response.execution_result.execution_time_seconds,
            "seconds"
        )

        print("\nRows:")

        print(
            json.dumps(
                response.execution_result.rows[:10],
                indent=2,
                ensure_ascii=False,
                default=str
            )
        )

    # ==========================================
    # EXPLANATION
    # ==========================================

    if response.explanation:

        print_section("5. EXPLANATION")

        print(
            response.explanation.model_dump_json(
                indent=2
            )
        )

    # ==========================================
    # WARNINGS
    # ==========================================

    if response.warnings:

        print_section("6. WARNINGS")

        for warning in response.warnings:

            print("-", warning)

    # ==========================================
    # ERRORS
    # ==========================================

    if response.error:

        print_section("7. ERROR")

        print(
            response.error.model_dump_json(
                indent=2
            )
        )

    # ==========================================
    # PERFORMANCE
    # ==========================================

    print_section("8. PERFORMANCE")

    print(
        response.performance.model_dump_json(
            indent=2
        )
    )

    # ==========================================
    # TOKEN USAGE
    # ==========================================

    print_section("9. TOKEN USAGE")

    print(
        response.usage.model_dump_json(
            indent=2
        )
    )


# ==========================================
# VALIDATE LIVE RESPONSE
# ==========================================

def validate_response(response):

    assert response.status == "success", (
        f"Unexpected status: {response.status}"
    )

    assert response.current_stage == "completed"

    assert response.error is None

    assert response.plan is not None

    assert "total_orders" in response.plan.metrics

    assert response.generation_result is not None

    assert response.validation_result is not None

    assert response.validation_result.is_valid

    assert response.execution_result is not None

    assert response.execution_result.success

    assert response.execution_result.row_count == 1

    assert len(response.execution_result.columns) == 1

    row = response.execution_result.rows[0]

    actual_value = next(iter(row.values()))

    assert int(actual_value) == 100000, (
        f"Expected 100000 orders, got {actual_value}"
    )

    assert response.explanation is not None

    assert response.explanation.chart_type == "kpi"

    assert response.performance.total_seconds > 0

    assert response.usage.total_requests >= 2

    assert response.usage.total_tokens > 0


# ==========================================
# MAIN
# ==========================================

def main():

    question = "What are the total orders?"

    print_section("LANGGRAPH LIVE INTEGRATION TEST")

    print("Question:", question)

    print("Reference Date:", REFERENCE_DATE)

    print("Maximum SQL Corrections: 2")

    response = graph_service.run(
        question=question,
        reference_date=REFERENCE_DATE,
        max_sql_retries=2
    )

    print_response(response)

    print_section("TEST VALIDATION")

    validate_response(response)

    print("TEST STATUS: PASSED")

    print_section("RATE LIMIT SUMMARY")

    print(
        json.dumps(
            llm_service.get_rate_limit_summary(),
            indent=2,
            default=str
        )
    )


if __name__ == "__main__":

    main()