from time import perf_counter
from datetime import date

from core.llm_client import (
    get_llm,
    get_structured_llm
)

from core.llm_config import get_llm_config

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)


def test_llm_connectivity():

    config = get_llm_config()

    print("\n===== LLM CONNECTIVITY TEST =====\n")

    print(f"Provider: {config.llm_provider}")
    print(f"Model: {config.llm_model}")

    total_start = perf_counter()

    # ==========================================
    # TEST 1: BASIC TEXT GENERATION
    # ==========================================

    print("\n===== TEST 1: TEXT GENERATION =====")

    llm = get_llm()

    start = perf_counter()

    response = llm.invoke(
        "Reply with exactly: CONNECTION SUCCESSFUL"
    )

    elapsed = perf_counter() - start

    # Extract text from the Gemini response
    if isinstance(response.content, str):

        response_text = response.content

    else:

        response_text = "".join(
            block.get("text", "")
            for block in response.content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    print(f"Response: {response_text}")
    print(f"Response Time: {elapsed:.2f} seconds")
    print(f"Token Usage: {response.usage_metadata}")

    assert "CONNECTION SUCCESSFUL" in response_text

    print("Text Generation: PASS")

    # ==========================================
    # TEST 2: STRUCTURED QUERY PLAN
    # ==========================================

    print("\n===== TEST 2: QUERY PLANNING =====")

    planner_llm = get_structured_llm(QueryPlan)

    planner_prompt = """
    Convert the user question into a structured query plan.

    Available metric:
    - total_orders: Count distinct orders.order_id

    Available tables:
    - orders

    Available columns:
    - orders.order_id
    - orders.order_date
    - orders.order_status

    Rules:
    - Use only the available metric and schema.
    - Use inclusive start date and exclusive end date.
    - Do not generate SQL.
    - Use aggregation as the intent for a single KPI.

    User question:
    How many orders were placed in October 2026?
    """

    start = perf_counter()

    plan = planner_llm.invoke(planner_prompt)

    elapsed = perf_counter() - start

    assert isinstance(plan, QueryPlan)
    assert plan.intent == "aggregation"
    assert "total_orders" in plan.metrics
    assert "orders" in plan.required_tables
    assert plan.start_date == date(2026, 10, 1)
    assert plan.end_date == date(2026, 11, 1)

    print(plan.model_dump_json(indent=4))

    print(f"\nResponse Time: {elapsed:.2f} seconds")

    print("Structured Query Planning: PASS")

    # ==========================================
    # TEST 3: STRUCTURED SQL GENERATION
    # ==========================================

    print("\n===== TEST 3: SQL GENERATION =====")

    sql_llm = get_structured_llm(
        SQLGenerationResult
    )

    sql_prompt = f"""
    You are a MySQL query developer.

    Generate a read-only MySQL SELECT query
    using the following information.

    DATABASE SCHEMA:

    TABLE: orders

    COLUMNS:
    - order_id: INTEGER PRIMARY KEY
    - order_date: DATETIME
    - order_status: VARCHAR

    BUSINESS METRIC:

    total_orders = COUNT(DISTINCT orders.order_id)

    RULES:

    1. Generate only a SELECT query.
    2. Use only the supplied schema.
    3. Do not invent columns or tables.
    4. Use inclusive start date.
    5. Use exclusive end date.
    6. Do not filter order status.
    7. Return structured output.

    QUERY PLAN:

    {plan.model_dump_json(indent=4)}
    """

    start = perf_counter()

    sql_result = sql_llm.invoke(sql_prompt)

    elapsed = perf_counter() - start

    assert isinstance(
        sql_result,
        SQLGenerationResult
    )

    assert sql_result.sql.strip().upper().startswith(
        "SELECT"
    )

    assert "orders" in sql_result.tables_used

    print(f"\nGenerated SQL:\n{sql_result.sql}")

    print(f"\nExplanation:\n{sql_result.explanation}")

    print(f"\nTables Used: {sql_result.tables_used}")

    print(f"Assumptions: {sql_result.assumptions}")

    print(f"\nResponse Time: {elapsed:.2f} seconds")

    print("Structured SQL Generation: PASS")

    # ==========================================
    # FINAL SUMMARY
    # ==========================================

    total_elapsed = perf_counter() - total_start

    print("\n===== CONNECTIVITY SUMMARY =====\n")

    print("API Authentication: PASS")
    print("Model Accessibility: PASS")
    print("Text Generation: PASS")
    print("Structured Output: PASS")
    print("Query Planning: PASS")
    print("SQL Generation: PASS")

    print(f"\nTotal Execution Time: {total_elapsed:.2f} seconds")

    print("Logical LLM Requests: 3")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_llm_connectivity()