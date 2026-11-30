from datetime import date
from unittest.mock import patch

import pytest

from agents.sql_writer_agent import SQLWriterAgent

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)

from core.exceptions import SQLGenerationError


def test_sql_writer_initial():

    print("\n===== SQL WRITER INITIAL TEST =====\n")

    agent = SQLWriterAgent()

    # ==========================================
    # TEST 1: AGENT INITIALIZATION
    # ==========================================

    assert isinstance(
        agent,
        SQLWriterAgent
    )

    print("Agent Initialization: PASS")

    # ==========================================
    # TEST 2: CREATE SAMPLE QUERY PLAN
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"],
        start_date=date(2026, 10, 1),
        end_date=date(2026, 11, 1)
    )

    assert isinstance(plan, QueryPlan)

    print("Sample Query Plan: PASS")

    # ==========================================
    # TEST 3: MOCK SQL GENERATION
    # ==========================================

    mock_result = SQLGenerationResult(
        sql=(
            "SELECT COUNT(DISTINCT order_id) "
            "AS total_orders "
            "FROM orders "
            "WHERE order_date >= '2026-10-01' "
            "AND order_date < '2026-11-01'"
        ),
        explanation=(
            "Counts distinct orders during October 2026."
        ),
        tables_used=["orders"],
        assumptions=[]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ) as mock_llm:

        result = agent.generate(
            question="Total orders in October 2026",
            plan=plan
        )

        assert isinstance(
            result,
            SQLGenerationResult
        )

        assert result.sql == mock_result.sql

        assert result.tables_used == ["orders"]

        mock_llm.assert_called_once()

        arguments = mock_llm.call_args.kwargs

        assert (
            arguments["schema"]
            is SQLGenerationResult
        )

        prompt = arguments["prompt"]

        assert "TABLE: orders" in prompt

        assert "TABLE: inventory\n" not in prompt

        assert "2026-10-01" in prompt

        assert "2026-11-01" in prompt

    print("Mock SQL Generation: PASS")

    print("Relevant Context Integration: PASS")

    # ==========================================
    # TEST 4: CLARIFICATION PLAN REJECTION
    # ==========================================

    clarification_plan = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question=(
            "Should sellers be ranked by revenue or profit?"
        )
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured"
    ) as mock_llm:

        with pytest.raises(SQLGenerationError):

            agent.generate(
                question="Which seller is best?",
                plan=clarification_plan
            )

        mock_llm.assert_not_called()

    print("Clarification Plan Rejection: PASS")

    # ==========================================
    # TEST 5: UNSUPPORTED PLAN REJECTION
    # ==========================================

    unsupported_plan = QueryPlan(
        intent="unsupported"
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured"
    ) as mock_llm:

        with pytest.raises(SQLGenerationError):

            agent.generate(
                question="Delete all orders",
                plan=unsupported_plan
            )

        mock_llm.assert_not_called()

    print("Unsupported Plan Rejection: PASS")

    # ==========================================
    # TEST 6: INVALID QUESTION
    # ==========================================

    with pytest.raises(ValueError):

        agent.generate(
            question="",
            plan=plan
        )

    print("Invalid Question Rejection: PASS")

    # ==========================================
    # DISPLAY GENERATED RESULT
    # ==========================================

    print("\n===== SAMPLE SQL GENERATION RESULT =====\n")

    print(
        result.model_dump_json(
            indent=4
        )
    )

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_sql_writer_initial()