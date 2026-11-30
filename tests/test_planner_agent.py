from datetime import date
from unittest.mock import patch

import pytest

from core.agent_schemas import QueryPlan

from core.exceptions import (
    LLMTimeoutError,
    PlanningError
)

from agents.planner_agent import PlannerAgent


def test_planner_agent():

    print("\n===== PLANNER AGENT TEST =====\n")

    agent = PlannerAgent()

    # ==========================================
    # TEST 1: AGENT INITIALIZATION
    # ==========================================

    assert isinstance(agent, PlannerAgent)

    print("Agent Initialization: PASS")

    # ==========================================
    # TEST 2: INVALID QUESTIONS
    # ==========================================

    with pytest.raises(ValueError):

        agent.plan("")

    with pytest.raises(ValueError):

        agent.plan("   ")

    with pytest.raises(ValueError):

        agent.plan(None)

    with pytest.raises(ValueError):

        agent.plan("a" * 2001)

    print("Question Validation: PASS")

    # ==========================================
    # TEST 3: AGGREGATION QUERY PLAN
    # ==========================================

    mock_plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"],
        dimensions=[],
        filters=[],
        needs_clarification=False
    )

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        return_value=mock_plan
    ) as mock_llm:

        result = agent.plan(
            "What are the total orders?"
        )

        assert isinstance(result, QueryPlan)

        assert result.intent == "aggregation"

        assert result.metrics == ["total_orders"]

        assert result.required_tables == ["orders"]

        mock_llm.assert_called_once()

    print("Aggregation Planning: PASS")

    # ==========================================
    # TEST 4: RANKING QUERY PLAN
    # ==========================================

    ranking_plan = QueryPlan(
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
        sort_order="DESC",
        needs_clarification=False
    )

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        return_value=ranking_plan
    ):

        result = agent.plan(
            "Top 5 categories by revenue in October 2026"
        )

        assert result.intent == "ranking"

        assert result.limit == 5

        assert result.sort_order == "DESC"

        assert result.metrics == ["revenue"]

    print("Ranking Planning: PASS")

    # ==========================================
    # TEST 5: CLARIFICATION HANDLING
    # ==========================================

    clarification_plan = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question=(
            "Should seller performance be measured "
            "by revenue or gross profit?"
        )
    )

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        return_value=clarification_plan
    ):

        result = agent.plan(
            "Which seller is performing best?"
        )

        assert result.needs_clarification is True

        assert result.clarification_question

    print("Clarification Handling: PASS")

    # ==========================================
    # TEST 6: UNSUPPORTED QUESTION
    # ==========================================

    unsupported_plan = QueryPlan(
        intent="unsupported",
        needs_clarification=False
    )

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        return_value=unsupported_plan
    ):

        result = agent.plan(
            "Predict revenue for 2030"
        )

        assert result.intent == "unsupported"

    print("Unsupported Question Handling: PASS")

    # ==========================================
    # TEST 7: PROMPT AND CONTEXT INTEGRATION
    # ==========================================

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        return_value=mock_plan
    ) as mock_llm:

        agent.plan(
            "Total orders last month",
            reference_date=date(2026, 11, 28)
        )

        arguments = mock_llm.call_args.kwargs

        prompt = arguments["prompt"]

        assert arguments["schema"] is QueryPlan

        assert "Total orders last month" in prompt

        assert "2026-11-28" in prompt

        assert "Table: orders" in prompt

        assert "Metric Key: total_orders" in prompt

    print("Prompt and Context Integration: PASS")

    # ==========================================
    # TEST 8: LLM ERROR PROPAGATION
    # ==========================================

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        side_effect=LLMTimeoutError()
    ):

        with pytest.raises(LLMTimeoutError):

            agent.plan("Total revenue")

    print("LLM Error Propagation: PASS")

    # ==========================================
    # TEST 9: INVALID LLM RESPONSE
    # ==========================================

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        return_value={"invalid": "response"}
    ):

        with pytest.raises(PlanningError):

            agent.plan("Total orders")

    print("Invalid Response Rejection: PASS")

    # ==========================================
    # TEST 10: UNEXPECTED ERROR HANDLING
    # ==========================================

    with patch(
        "agents.planner_agent.llm_service.invoke_structured",
        side_effect=RuntimeError("Unexpected error")
    ):

        with pytest.raises(PlanningError):

            agent.plan("Total orders")

    print("Unexpected Error Handling: PASS")

    # ==========================================
    # DISPLAY SAMPLE QUERY PLAN
    # ==========================================

    print("\n===== SAMPLE QUERY PLAN =====\n")

    print(
        ranking_plan.model_dump_json(
            indent=4
        )
    )

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_planner_agent()