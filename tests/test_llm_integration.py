import pytest

from core.llm_service import llm_service
from core.agent_schemas import QueryPlan


def test_llm_integration():

    print("\n===== LIVE LLM INTEGRATION TEST =====\n")

    initial_usage = llm_service.get_usage_summary()

    initial_limits = llm_service.get_rate_limit_summary()

    # ==========================================
    # TEST 1: LIVE TEXT RESPONSE
    # ==========================================

    response = llm_service.invoke(
        "Reply with exactly: INTEGRATION SUCCESSFUL"
    )

    assert "INTEGRATION SUCCESSFUL" in response

    print(f"Response: {response}")

    print("Live Text Invocation: PASS")

    # ==========================================
    # TEST 2: LIVE STRUCTURED RESPONSE
    # ==========================================

    prompt = """
    Convert the following question into a structured query plan.

    Question:
    What are the total orders in October 2026?

    Requirements:
    - Intent: aggregation
    - Metric: total_orders
    - Required table: orders
    - Start date: 2026-10-01
    - End date: 2026-11-01 (exclusive)
    - Include all order statuses.
    - No grouping required.
    - No clarification required.
    """

    plan = llm_service.invoke_structured(
        prompt,
        QueryPlan
    )

    assert isinstance(plan, QueryPlan)

    assert plan.intent == "aggregation"

    assert "total_orders" in plan.metrics

    assert "orders" in plan.required_tables

    assert str(plan.start_date) == "2026-10-01"

    assert str(plan.end_date) == "2026-11-01"

    assert plan.needs_clarification is False

    print("\n===== STRUCTURED RESPONSE =====\n")

    print(plan.model_dump_json(indent=4))

    print("\nLive Structured Invocation: PASS")

    # ==========================================
    # TEST 3: ACTUAL TOKEN TRACKING
    # ==========================================

    usage = llm_service.get_usage_summary()

    assert (
        usage["total_requests"]
        - initial_usage["total_requests"]
        == 2
    )

    assert (
        usage["successful_requests"]
        - initial_usage["successful_requests"]
        == 2
    )

    assert (
        usage["input_tokens"]
        > initial_usage["input_tokens"]
    )

    assert (
        usage["output_tokens"]
        > initial_usage["output_tokens"]
    )

    assert (
        usage["total_tokens"]
        > initial_usage["total_tokens"]
    )

    print("Actual Token Tracking: PASS")

    # ==========================================
    # TEST 4: LATENCY TRACKING
    # ==========================================

    assert (
        usage["total_latency_seconds"]
        > initial_usage["total_latency_seconds"]
    )

    assert usage["average_latency_seconds"] > 0

    print("Actual Latency Tracking: PASS")

    # ==========================================
    # TEST 5: RATE LIMIT ACCOUNTING
    # ==========================================

    limits = llm_service.get_rate_limit_summary()

    assert (
        limits["rpd_used"]
        - initial_limits["rpd_used"]
        == 2
    )

    assert limits["tpm_used"] > 0

    print("Rate Limit Accounting: PASS")

    # ==========================================
    # TEST 6: INVALID PROMPT
    # ==========================================

    with pytest.raises(ValueError):

        llm_service.invoke("")

    updated_usage = llm_service.get_usage_summary()

    assert (
        updated_usage["total_requests"]
        == usage["total_requests"]
    )

    print("Invalid Prompt Rejection: PASS")

    # ==========================================
    # DISPLAY USAGE SUMMARY
    # ==========================================

    print("\n===== ACTUAL USAGE SUMMARY =====\n")

    for key, value in usage.items():

        print(f"{key}: {value}")

    # ==========================================
    # DISPLAY RATE LIMIT SUMMARY
    # ==========================================

    print("\n===== LOCAL RATE LIMIT SUMMARY =====\n")

    for key, value in limits.items():

        print(f"{key}: {value}")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_llm_integration()