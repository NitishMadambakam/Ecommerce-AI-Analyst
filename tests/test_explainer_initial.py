from unittest.mock import patch

from core.agent_schemas import (
    QueryPlan,
    QueryExecutionResult,
    ExplanationResult
)

from core.exceptions import (
    LLMServiceUnavailableError
)

from agents.explainer_agent import (
    explainer_agent
)


# ==========================================
# HELPERS
# ==========================================

def create_plan(
    metric="total_orders",
    intent="aggregation",
    dimensions=None
):

    return QueryPlan(
        intent=intent,
        metrics=[metric] if metric else [],
        dimensions=dimensions or [],
        required_tables=["orders"]
    )


def create_result(columns, rows):

    return QueryExecutionResult(
        success=True,
        columns=columns,
        rows=rows,
        row_count=len(rows),
        execution_time_seconds=0.05,
        error=None
    )


# ==========================================
# 1. TOTAL ORDERS KPI
# ==========================================

def test_total_orders():

    with patch(
        "agents.explainer_agent."
        "llm_service.invoke_structured"
    ) as mocked_llm:

        result = explainer_agent.explain(
            question="What are the total orders?",
            plan=create_plan(),
            execution_result=create_result(
                ["total_orders"],
                [{"total_orders": 100000}]
            )
        )

        assert result.chart_type == "kpi"

        assert "100,000" in result.answer

        assert result.y_axis == "total_orders"

        mocked_llm.assert_not_called()


# ==========================================
# 2. MONETARY KPI
# ==========================================

def test_revenue():

    result = explainer_agent.explain(
        question="What is the total revenue?",
        plan=create_plan(metric="revenue"),
        execution_result=create_result(
            ["revenue"],
            [{"revenue": "1250000.75"}]
        )
    )

    assert result.chart_type == "kpi"

    assert "₹1,250,000.75" in result.answer


# ==========================================
# 3. PERCENTAGE KPI
# ==========================================

def test_cancellation_rate():

    result = explainer_agent.explain(
        question="What is the cancellation rate?",
        plan=create_plan(
            metric="cancellation_rate"
        ),
        execution_result=create_result(
            ["cancellation_rate"],
            [{"cancellation_rate": "5.01"}]
        )
    )

    assert result.chart_type == "kpi"

    assert "5.01%" in result.answer


# ==========================================
# 4. EMPTY RESULTS
# ==========================================

def test_empty_results():

    result = explainer_agent.explain(
        question="Show matching orders.",
        plan=create_plan(),
        execution_result=create_result(
            ["order_id"],
            []
        )
    )

    assert result.chart_type == "none"

    assert "No matching records" in result.answer


# ==========================================
# 5. FAILED EXECUTION
# ==========================================

def test_failed_execution():

    execution_result = QueryExecutionResult(
        success=False,
        columns=[],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01,
        error="Database connection failed."
    )

    result = explainer_agent.explain(
        question="Show total orders.",
        plan=create_plan(),
        execution_result=execution_result
    )

    assert result.chart_type == "none"

    assert "could not be completed" in result.answer


# ==========================================
# 6. GROUPED ANALYSIS
# ==========================================

def test_grouped_analysis():

    mocked_explanation = ExplanationResult(
        answer=(
            "Electronics generated higher revenue "
            "than Fashion."
        ),
        insights=[
            "Electronics leads among the returned categories."
        ],
        chart_type="bar",
        chart_title="Revenue by Category",
        x_axis="category",
        y_axis="revenue",
        limitations=[]
    )

    with patch(
        "agents.explainer_agent."
        "llm_service.invoke_structured",
        return_value=mocked_explanation
    ) as mocked_llm:

        result = explainer_agent.explain(
            question="Show revenue by category.",
            plan=create_plan(
                metric="revenue",
                dimensions=[
                    "categories.category_name"
                ]
            ),
            execution_result=create_result(
                ["category", "revenue"],
                [
                    {
                        "category": "Electronics",
                        "revenue": "1500000.75"
                    },
                    {
                        "category": "Fashion",
                        "revenue": "950000.50"
                    }
                ]
            )
        )

        assert result.chart_type == "bar"

        assert result.x_axis == "category"

        assert result.y_axis == "revenue"

        mocked_llm.assert_called_once()


# ==========================================
# 7. LLM FALLBACK
# ==========================================

def test_llm_fallback():

    with patch(
        "agents.explainer_agent."
        "retry_handler.execute",
        side_effect=LLMServiceUnavailableError(
            "Service unavailable."
        )
    ):

        result = explainer_agent.explain(
            question="Show revenue by category.",
            plan=create_plan(
                metric="revenue",
                dimensions=[
                    "categories.category_name"
                ]
            ),
            execution_result=create_result(
                ["category", "revenue"],
                [
                    {
                        "category": "Electronics",
                        "revenue": "1500.50"
                    },
                    {
                        "category": "Fashion",
                        "revenue": "1000.75"
                    }
                ]
            )
        )

        assert result.chart_type == "table"

        assert "2 result rows" in result.answer

        assert any(
            "temporarily unavailable" in limitation
            for limitation in result.limitations
        )