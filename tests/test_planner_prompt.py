from datetime import date

import pytest

from prompts.planner_prompt import (
    PLANNER_PROMPT,
    build_planner_prompt
)

from core.context_builder import context_builder


def test_planner_prompt():

    print("\n===== PLANNER PROMPT TEST =====\n")

    # ==========================================
    # TEST 1: TEMPLATE VALIDATION
    # ==========================================

    assert "{question}" in PLANNER_PROMPT
    assert "{context}" in PLANNER_PROMPT

    print("Prompt Template: PASS")

    # ==========================================
    # TEST 2: BUILD CONTEXT
    # ==========================================

    context = context_builder.build_planner_context(
        reference_date=date(2026, 11, 28)
    )

    formatted_context = (
        context_builder.format_context(context)
    )

    assert formatted_context

    print("Context Generation: PASS")

    # ==========================================
    # TEST 3: BUILD PROMPT
    # ==========================================

    question = (
        "Show the top 5 categories "
        "by revenue in October 2026."
    )

    prompt = build_planner_prompt(
        question=question,
        context=formatted_context
    )

    assert prompt

    print("Prompt Generation: PASS")

    # ==========================================
    # TEST 4: QUESTION INJECTION
    # ==========================================

    assert question in prompt

    assert "{question}" not in prompt

    print("Question Injection: PASS")

    # ==========================================
    # TEST 5: SCHEMA CONTEXT
    # ==========================================

    assert "Table: orders" in prompt

    assert "Table: categories" in prompt

    assert "Table: order_items" in prompt

    print("Schema Context Injection: PASS")

    # ==========================================
    # TEST 6: BUSINESS CONTEXT
    # ==========================================

    assert "Metric Key: revenue" in prompt

    assert "Metric Key: gross_profit" in prompt

    assert "Metric Key: total_orders" in prompt

    print("Business Context Injection: PASS")

    # ==========================================
    # TEST 7: DATE CONTEXT
    # ==========================================

    assert "2026-11-28" in prompt

    assert "End Date: Exclusive" in prompt

    print("Date Context Injection: PASS")

    # ==========================================
    # TEST 8: SECURITY INSTRUCTIONS
    # ==========================================

    assert "SECURITY" in prompt

    assert "untrusted input" in prompt

    assert "Never generate SQL statements" in prompt

    print("Security Instructions: PASS")

    # ==========================================
    # TEST 9: OUTPUT REQUIREMENTS
    # ==========================================

    required_fields = [
        "intent",
        "metrics",
        "required_tables",
        "dimensions",
        "filters",
        "start_date",
        "end_date",
        "limit",
        "sort_order",
        "needs_clarification",
        "clarification_question"
    ]

    for field in required_fields:

        assert field in prompt

    print("Output Requirements: PASS")

    # ==========================================
    # TEST 10: INVALID INPUT
    # ==========================================

    with pytest.raises(ValueError):

        build_planner_prompt(
            question="",
            context=formatted_context
        )

    with pytest.raises(ValueError):

        build_planner_prompt(
            question=question,
            context=""
        )

    print("Invalid Input Rejection: PASS")

    # ==========================================
    # DISPLAY SUMMARY
    # ==========================================

    print("\n===== PROMPT SUMMARY =====\n")

    print(f"Question: {question}")

    print(f"Prompt Characters: {len(prompt)}")

    print(f"Prompt Words: {len(prompt.split())}")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_planner_prompt()