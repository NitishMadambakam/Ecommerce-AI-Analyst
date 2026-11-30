import pytest

from datetime import date
from pydantic import ValidationError

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)

from core.llm_client import get_structured_llm


def test_agent_schemas():

    print("\n===== AGENT SCHEMAS TEST =====\n")

    # ==========================================
    # TEST 1: PLANNER SCHEMA
    # ==========================================

    plan = QueryPlan(
        intent="ranking",
        metrics=["revenue"],
        required_tables=[
            "orders",
            "order_items",
            "products",
            "categories"
        ],
        dimensions=[
            "categories.category_name"
        ],
        start_date=date(2026, 10, 1),
        end_date=date(2026, 11, 1),
        limit=5,
        sort_order="DESC"
    )

    assert plan.intent == "ranking"
    assert plan.limit == 5

    print("Planner Schema: PASS")

    # ==========================================
    # TEST 2: SQL WRITER SCHEMA
    # ==========================================

    sql_result = SQLGenerationResult(
        sql="SELECT COUNT(*) FROM orders",
        explanation="Counts all orders.",
        tables_used=["orders"]
    )

    assert sql_result.sql.startswith("SELECT")

    print("SQL Writer Schema: PASS")

    # ==========================================
    # TEST 3: VALIDATOR SCHEMA
    # ==========================================

    validation = SQLValidationResult(
        is_valid=True,
        validated_sql="SELECT COUNT(*) FROM orders"
    )

    assert validation.is_valid

    print("Validator Schema: PASS")

    # ==========================================
    # TEST 4: EXECUTOR SCHEMA
    # ==========================================

    execution = QueryExecutionResult(
        success=True,
        columns=["total_orders"],
        rows=[
            {"total_orders": 100000}
        ],
        row_count=1,
        execution_time_seconds=0.02
    )

    assert execution.row_count == 1

    print("Executor Schema: PASS")

    # ==========================================
    # TEST 5: EXPLAINER SCHEMA
    # ==========================================

    explanation = ExplanationResult(
        answer="There are 100,000 total orders.",
        insights=[
            "The database contains 100,000 orders."
        ],
        chart_type="kpi"
    )

    assert explanation.chart_type == "kpi"

    print("Explainer Schema: PASS")

    # ==========================================
    # TEST 6: INVALID DATE RANGE
    # ==========================================

    with pytest.raises(ValidationError):

        QueryPlan(
            intent="trend",
            start_date=date(2026, 11, 1),
            end_date=date(2026, 10, 1)
        )

    print("Invalid Date Rejection: PASS")

    # ==========================================
    # TEST 7: INVALID SQL VALIDATION RESULT
    # ==========================================

    with pytest.raises(ValidationError):

        SQLValidationResult(
            is_valid=True
        )

    print("Invalid Validation Result Rejection: PASS")

    # ==========================================
    # TEST 8: INVALID EXECUTION RESULT
    # ==========================================

    with pytest.raises(ValidationError):

        QueryExecutionResult(
            success=True,
            rows=[{"total_orders": 100000}],
            row_count=5
        )

    print("Invalid Execution Result Rejection: PASS")

    # ==========================================
    # TEST 9: JSON SERIALIZATION
    # ==========================================

    json_output = plan.model_dump_json(indent=4)

    restored_plan = QueryPlan.model_validate_json(
        json_output
    )

    assert restored_plan == plan

    print("JSON Serialization: PASS")

    # ==========================================
    # TEST 10: STRUCTURED LLM INITIALIZATION
    # ==========================================

    for schema in [
        QueryPlan,
        SQLGenerationResult,
        ExplanationResult
    ]:

        structured_llm = get_structured_llm(schema)

        assert structured_llm is not None

    print("Structured LLM Initialization: PASS")

    # ==========================================
    # DISPLAY SAMPLE OUTPUT
    # ==========================================

    print("\n===== SAMPLE PLANNER OUTPUT =====\n")

    print(json_output)

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_agent_schemas()