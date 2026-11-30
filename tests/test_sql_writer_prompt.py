from datetime import date

import pytest

from core.agent_schemas import QueryPlan
from core.context_builder import context_builder

from prompts.sql_writer_prompt import (
    SQL_WRITER_PROMPT,
    build_sql_writer_prompt
)


def test_sql_writer_prompt():

    print("\n===== SQL WRITER PROMPT TEST =====\n")

    # ==========================================
    # TEST 1: TEMPLATE VALIDATION
    # ==========================================

    assert "{question}" in SQL_WRITER_PROMPT

    assert "{query_plan}" in SQL_WRITER_PROMPT

    assert "{context}" in SQL_WRITER_PROMPT

    print("Prompt Template: PASS")

    # ==========================================
    # TEST 2: CREATE SAMPLE QUERY PLAN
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

    serialized_plan = plan.model_dump_json(
        indent=2
    )

    assert serialized_plan

    print("Query Plan Serialization: PASS")

    # ==========================================
    # TEST 3: BUILD RELEVANT CONTEXT
    # ==========================================

    context = context_builder.build_sql_context(
        table_names=plan.required_tables,
        metric_keys=plan.metrics
    )

    formatted_context = (
        context_builder.format_context(context)
    )

    assert formatted_context

    assert context["sql_dialect"] == "MySQL"

    print("Relevant Context Generation: PASS")

    # ==========================================
    # TEST 4: BUILD SQL WRITER PROMPT
    # ==========================================

    question = (
        "Show top 5 categories by revenue "
        "in October 2026"
    )

    prompt = build_sql_writer_prompt(
        question=question,
        query_plan=serialized_plan,
        context=formatted_context
    )

    assert prompt

    print("Prompt Generation: PASS")

    # ==========================================
    # TEST 5: QUESTION INJECTION
    # ==========================================

    assert question in prompt

    assert "{question}" not in prompt

    print("Question Injection: PASS")

    # ==========================================
    # TEST 6: QUERY PLAN INJECTION
    # ==========================================

    assert '"intent": "ranking"' in prompt

    assert '"limit": 5' in prompt

    assert '"sort_order": "DESC"' in prompt

    assert "{query_plan}" not in prompt

    print("Query Plan Injection: PASS")

    # ==========================================
    # TEST 7: RELEVANT SCHEMA
    # ==========================================

    for table in [
        "orders",
        "order_items",
        "products",
        "categories"
    ]:

        assert f"TABLE: {table}" in prompt

    print("Relevant Schema Injection: PASS")

    # ==========================================
    # TEST 8: UNRELATED SCHEMA EXCLUSION
    # ==========================================

    for table in [
        "warehouses",
        "inventory",
        "payments",
        "customers",
        "returns",
        "sellers"
    ]:

        assert f"TABLE: {table}\n" not in prompt

    print("Unrelated Schema Exclusion: PASS")

    # ==========================================
    # TEST 9: BUSINESS METRIC CONTEXT
    # ==========================================

    assert "Delivered" in prompt

    assert "discount_percent" in prompt

    assert "unit_price" in prompt

    print("Business Metric Injection: PASS")

    # ==========================================
    # TEST 10: DATE CONTEXT
    # ==========================================

    assert "2026-10-01" in prompt

    assert "2026-11-01" in prompt

    assert "End dates are exclusive" in prompt

    print("Date Context Injection: PASS")

    # ==========================================
    # TEST 11: SECURITY INSTRUCTIONS
    # ==========================================

    assert "Only SELECT queries are permitted" in prompt

    assert "Never generate multiple SQL statements" in prompt

    assert "LOAD_FILE" in prompt

    assert "SLEEP" in prompt

    assert "SECURITY" in prompt

    print("Security Instructions: PASS")

    # ==========================================
    # TEST 12: OUTPUT REQUIREMENTS
    # ==========================================

    for field in [
        "sql",
        "explanation",
        "tables_used",
        "assumptions"
    ]:

        assert field in prompt

    print("Output Requirements: PASS")

    # ==========================================
    # TEST 13: INVALID INPUT
    # ==========================================

    with pytest.raises(ValueError):

        build_sql_writer_prompt(
            question="",
            query_plan=serialized_plan,
            context=formatted_context
        )

    with pytest.raises(ValueError):

        build_sql_writer_prompt(
            question=question,
            query_plan="",
            context=formatted_context
        )

    with pytest.raises(ValueError):

        build_sql_writer_prompt(
            question=question,
            query_plan=serialized_plan,
            context=""
        )

    print("Invalid Input Rejection: PASS")

    # ==========================================
    # DISPLAY SUMMARY
    # ==========================================

    print("\n===== SQL WRITER PROMPT SUMMARY =====\n")

    print(f"Question: {question}")

    print(
        f"Relevant Tables: "
        f"{context['required_tables']}"
    )

    print(
        f"Relevant Table Count: "
        f"{len(context['required_tables'])}"
    )

    print(f"Prompt Characters: {len(prompt)}")

    print(f"Prompt Words: {len(prompt.split())}")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_sql_writer_prompt()