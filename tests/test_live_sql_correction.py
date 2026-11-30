import sys

from datetime import date
from unittest.mock import patch

from core.agent_schemas import SQLGenerationResult

from workflow.graph_state import create_initial_state

from workflow.compiled_graph import get_compiled_graph

from core.llm_service import llm_service


# ==========================================
# UTF-8 SUPPORT
# ==========================================

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


# ==========================================
# CONFIGURATION
# ==========================================

QUESTION = "What are the total orders?"

REFERENCE_DATE = date(2026, 11, 28)

INVALID_SQL = """
SELECT COUNT(invalid_column) AS total_orders
FROM orders
""".strip()


# ==========================================
# PRINT SECTION
# ==========================================

def print_section(title):

    print("\n" + "=" * 60)

    print(title)

    print("=" * 60)


# ==========================================
# VALIDATE FINAL STATE
# ==========================================

def validate_result(result):

    assert result["status"] == "success", (
        f"Unexpected status: {result['status']}"
    )

    assert result["current_stage"] == "completed"

    assert result["error"] is None

    assert 1 <= result["sql_retry_count"] <= 2

    assert result["generation_result"] is not None

    assert result["generation_result"].sql != INVALID_SQL

    assert result["validation_result"] is not None

    assert result["validation_result"].is_valid

    assert result["execution_result"] is not None

    assert result["execution_result"].success

    assert result["execution_result"].row_count == 1

    assert len(
        result["execution_result"].columns
    ) == 1

    row = result["execution_result"].rows[0]

    actual_value = next(iter(row.values()))

    assert int(actual_value) == 100000, (
        f"Expected 100000 orders, got {actual_value}"
    )

    assert result["explanation"] is not None

    assert result["explanation"].chart_type == "kpi"

    visited_nodes = result["visited_nodes"]

    assert "sql_correction" in visited_nodes

    assert visited_nodes.count(
        "sql_validator"
    ) == result["sql_retry_count"] + 1

    assert visited_nodes.count(
        "sql_executor"
    ) == 1

    executor_index = visited_nodes.index(
        "sql_executor"
    )

    assert visited_nodes[
        executor_index - 1
    ] == "sql_validator"


# ==========================================
# MAIN
# ==========================================

def main():

    print_section("LIVE SQL CORRECTION TEST")

    print("Question:", QUESTION)

    print("Maximum SQL Corrections: 2")

    print_section("1. INJECTED INVALID SQL")

    print(INVALID_SQL)

    invalid_generation = SQLGenerationResult(
        sql=INVALID_SQL,
        explanation="Deliberately injected invalid column.",
        tables_used=["orders"]
    )

    state = create_initial_state(
        question=QUESTION,
        reference_date=REFERENCE_DATE,
        max_sql_retries=2
    )

    graph = get_compiled_graph()

    # Only SQL Writer is mocked.
    # All remaining agents are real.

    with patch(
        "workflow.graph_nodes.sql_writer_agent.generate",
        return_value=invalid_generation
    ) as writer:

        result = graph.invoke(
            state,
            config={
                "recursion_limit": 25
            }
        )

        writer.assert_called_once()

    print_section("2. WORKFLOW STATUS")

    print("Request ID:", result["request_id"])

    print("Status:", result["status"])

    print("Current Stage:", result["current_stage"])

    print("Message:", result["message"])

    print_section("3. NODE EXECUTION HISTORY")

    for index, node in enumerate(
        result["visited_nodes"],
        start=1
    ):

        print(f"{index}. {node}")

    print_section("4. SQL CORRECTION SUMMARY")

    print(
        "Correction Attempts:",
        result["sql_retry_count"]
    )

    print(
        "Maximum Corrections:",
        result["max_sql_retries"]
    )

    print("\nPrevious SQL:")

    print(result["previous_sql"])

    if result["generation_result"]:

        print("\nLatest Generated SQL:")

        print(
            result["generation_result"].sql
        )

    print_section("5. FINAL VALIDATION")

    if result["validation_result"]:

        print(
            result["validation_result"]
            .model_dump_json(indent=2)
        )

    print_section("6. DATABASE EXECUTION")

    if result["execution_result"]:

        print(
            result["execution_result"]
            .model_dump_json(indent=2)
        )

    print_section("7. FINAL EXPLANATION")

    if result["explanation"]:

        print(
            result["explanation"]
            .model_dump_json(indent=2)
        )

    print_section("8. AGENT PERFORMANCE")

    print(
        result["performance"]
        .model_dump_json(indent=2)
    )

    print_section("9. TOKEN USAGE")

    print(
        llm_service.get_usage_summary()
    )

    if result["error"]:

        print_section("WORKFLOW ERROR")

        print(
            result["error"]
            .model_dump_json(indent=2)
        )

    print_section("10. TEST VALIDATION")

    validate_result(result)

    print("TEST STATUS: PASSED")


if __name__ == "__main__":

    main()