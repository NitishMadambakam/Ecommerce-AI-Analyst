import pytest

from unittest.mock import patch

from core.agent_schemas import (
    QueryPlan,
    QueryExecutionResult,
    ExplanationResult
)

from core.exceptions import (
    ExplanationError,
    RateLimitExceededError,
    LLMTimeoutError,
    LLMServiceUnavailableError
)

from agents.explainer_agent import explainer_agent


# ==========================================
# TEST HELPERS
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


def create_grouped_plan():

    return create_plan(
        metric="revenue",
        dimensions=["categories.category_name"]
    )


def create_grouped_result():

    return create_result(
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


@pytest.fixture(autouse=True)
def mock_llm():

    with patch(
        "agents.explainer_agent.retry_handler.execute"
    ) as mocked:

        mocked.return_value = ExplanationResult(
            answer="Electronics has higher revenue.",
            insights=["Electronics leads the returned categories."],
            chart_type="bar",
            chart_title="Revenue by Category",
            x_axis="category",
            y_axis="revenue",
            limitations=[]
        )

        yield mocked


# ==========================================
# 1. NUMERICAL FORMATTING
# ==========================================

@pytest.mark.parametrize(
    "value,metric,expected",
    [
        (100000, "total_orders", "100,000"),

        (0, "total_orders", "0"),

        ("1250000.75", "revenue", "₹1,250,000.75"),

        ("0.00", "revenue", "₹0.00"),

        ("-2500.50", "gross_profit", "₹-2,500.50"),

        ("5.01", "cancellation_rate", "5.01%"),

        ("25.75", "profit_margin", "25.75%"),

        ("0", "return_rate", "0.00%")
    ]
)
def test_numeric_formatting(value, metric, expected):

    result = explainer_agent.format_numeric_value(
        value,
        metric
    )

    assert result == expected


# ==========================================
# 2. DETERMINISTIC KPI
# ==========================================

def test_single_kpi(mock_llm):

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

    mock_llm.assert_not_called()


def test_zero_kpi(mock_llm):

    result = explainer_agent.explain(
        question="Show total orders.",
        plan=create_plan(),
        execution_result=create_result(
            ["total_orders"],
            [{"total_orders": 0}]
        )
    )

    assert result.chart_type == "kpi"

    assert "is 0" in result.answer

    mock_llm.assert_not_called()


def test_null_kpi(mock_llm):

    result = explainer_agent.explain(
        question="Show total revenue.",
        plan=create_plan(metric="revenue"),
        execution_result=create_result(
            ["revenue"],
            [{"revenue": None}]
        )
    )

    assert result.chart_type == "none"

    assert "No value is available" in result.answer

    assert any(
        "NULL" in limitation
        for limitation in result.limitations
    )

    mock_llm.assert_not_called()


def test_non_numeric_kpi(mock_llm):

    result = explainer_agent.explain(
        question="Show total orders.",
        plan=create_plan(),
        execution_result=create_result(
            ["total_orders"],
            [{"total_orders": "Unavailable"}]
        )
    )

    assert result.chart_type == "table"

    mock_llm.assert_not_called()


# ==========================================
# 3. EMPTY AND FAILED EXECUTION
# ==========================================

def test_empty_results(mock_llm):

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

    mock_llm.assert_not_called()


def test_failed_execution(mock_llm):

    execution_result = QueryExecutionResult(
        success=False,
        columns=[],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01,
        error="Sensitive internal database error."
    )

    result = explainer_agent.explain(
        question="Show total orders.",
        plan=create_plan(),
        execution_result=execution_result
    )

    assert result.chart_type == "none"

    assert "could not be completed" in result.answer

    assert "Sensitive internal database error" not in (
        result.answer
    )

    mock_llm.assert_not_called()


# ==========================================
# 4. DETAILED RECORDS
# ==========================================

def test_detail_query(mock_llm):

    result = explainer_agent.explain(
        question="Show order details.",
        plan=create_plan(
            metric=None,
            intent="detail"
        ),
        execution_result=create_result(
            ["order_id", "order_status"],
            [
                {
                    "order_id": 101,
                    "order_status": "Delivered"
                },
                {
                    "order_id": 102,
                    "order_status": "Pending"
                }
            ]
        )
    )

    assert result.chart_type == "table"

    assert "2 result rows" in result.answer

    mock_llm.assert_not_called()


# ==========================================
# 5. PRIVACY SAFEGUARDS
# ==========================================

def test_sensitive_columns(mock_llm):

    result = explainer_agent.explain(
        question="Show revenue by customer.",
        plan=create_plan(
            metric="revenue",
            dimensions=["customers.email"]
        ),
        execution_result=create_result(
            ["email", "revenue"],
            [
                {
                    "email": "customer@example.com",
                    "revenue": "1500.50"
                }
            ]
        )
    )

    assert result.chart_type == "table"

    assert "customer@example.com" not in result.answer

    assert any(
        "sensitive" in limitation.lower()
        for limitation in result.limitations
    )

    mock_llm.assert_not_called()


def test_sensitive_only_columns(mock_llm):

    result = explainer_agent.explain(
        question="Show customer emails.",
        plan=create_plan(
            metric=None,
            intent="detail"
        ),
        execution_result=create_result(
            ["email"],
            [
                {"email": "customer@example.com"}
            ]
        )
    )

    assert result.chart_type == "none"

    mock_llm.assert_not_called()


# ==========================================
# 6. LLM ROUTING
# ==========================================

def test_grouped_analysis(mock_llm):

    result = explainer_agent.explain(
        question="Show revenue by category.",
        plan=create_grouped_plan(),
        execution_result=create_grouped_result()
    )

    assert result.chart_type == "bar"

    assert result.x_axis == "category"

    assert result.y_axis == "revenue"

    mock_llm.assert_called_once()


def test_trend_analysis(mock_llm):

    mock_llm.return_value = ExplanationResult(
        answer="Revenue increased in February.",
        chart_type="line",
        chart_title="Monthly Revenue",
        x_axis="month",
        y_axis="revenue"
    )

    result = explainer_agent.explain(
        question="Show monthly revenue.",
        plan=create_plan(
            metric="revenue",
            intent="trend",
            dimensions=["month"]
        ),
        execution_result=create_result(
            ["month", "revenue"],
            [
                {
                    "month": "2025-01",
                    "revenue": "1500.50"
                },
                {
                    "month": "2025-02",
                    "revenue": "2000.75"
                }
            ]
        )
    )

    assert result.chart_type == "line"

    assert result.x_axis == "month"

    mock_llm.assert_called_once()


def test_ranking_analysis(mock_llm):

    plan = create_grouped_plan().model_copy(
        update={
            "intent": "ranking",
            "limit": 5,
            "sort_order": "DESC"
        }
    )

    result = explainer_agent.explain(
        question="Show top 5 categories by revenue.",
        plan=plan,
        execution_result=create_grouped_result()
    )

    assert result.chart_type == "bar"

    mock_llm.assert_called_once()


# ==========================================
# 7. INVALID CHART FALLBACK
# ==========================================

def test_invalid_chart_axes(mock_llm):

    mock_llm.return_value = ExplanationResult(
        answer="Revenue by category.",
        chart_type="bar",
        x_axis="invalid_category",
        y_axis="invalid_revenue"
    )

    result = explainer_agent.explain(
        question="Show revenue by category.",
        plan=create_grouped_plan(),
        execution_result=create_grouped_result()
    )

    assert result.chart_type == "table"

    assert result.x_axis is None

    assert result.y_axis is None


def test_insight_limit(mock_llm):

    mock_llm.return_value = ExplanationResult(
        answer="Revenue by category.",
        insights=[
            "Insight 1",
            "Insight 2",
            "Insight 3",
            "Insight 4"
        ],
        chart_type="table"
    )

    result = explainer_agent.explain(
        question="Show revenue by category.",
        plan=create_grouped_plan(),
        execution_result=create_grouped_result()
    )

    assert len(result.insights) == 3


# ==========================================
# 8. LLM FAILURE FALLBACK
# ==========================================

@pytest.mark.parametrize(
    "error",
    [
        RateLimitExceededError("Rate limit exceeded."),

        LLMTimeoutError("Request timed out."),

        LLMServiceUnavailableError("Service unavailable.")
    ]
)
def test_llm_failure_fallback(error, mock_llm):

    mock_llm.side_effect = error

    result = explainer_agent.explain(
        question="Show revenue by category.",
        plan=create_grouped_plan(),
        execution_result=create_grouped_result()
    )

    assert result.chart_type == "table"

    assert "2 result rows" in result.answer

    assert any(
        "temporarily unavailable" in limitation
        for limitation in result.limitations
    )


def test_invalid_llm_response(mock_llm):

    mock_llm.return_value = {
        "invalid": "response"
    }

    result = explainer_agent.explain(
        question="Show revenue by category.",
        plan=create_grouped_plan(),
        execution_result=create_grouped_result()
    )

    assert result.chart_type == "table"

    assert any(
        "temporarily unavailable" in limitation
        for limitation in result.limitations
    )


# ==========================================
# 9. CONTEXT TRUNCATION
# ==========================================

def test_context_truncation(mock_llm):

    rows = [
        {
            "category": f"Category {index}",
            "revenue": "1500.50"
        }
        for index in range(100)
    ]

    execution_result = create_result(
        ["category", "revenue"],
        rows
    )

    result = explainer_agent.explain(
        question="Show revenue by category.",
        plan=create_grouped_plan(),
        execution_result=execution_result
    )

    assert any(
        "first 50 of 100" in limitation
        for limitation in result.limitations
    )

    assert execution_result.row_count == 100

    assert len(execution_result.rows) == 100

    mock_llm.assert_called_once()


# ==========================================
# 10. INPUT VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "question",
    [
        None,
        100,
        "",
        "   ",
        "a" * 2001
    ]
)
def test_invalid_question(question, mock_llm):

    with pytest.raises(ExplanationError):

        explainer_agent.explain(
            question=question,
            plan=create_plan(),
            execution_result=create_grouped_result()
        )

    mock_llm.assert_not_called()


def test_invalid_plan(mock_llm):

    with pytest.raises(ExplanationError):

        explainer_agent.explain(
            question="Show revenue.",
            plan={},
            execution_result=create_grouped_result()
        )

    mock_llm.assert_not_called()


def test_invalid_execution_result(mock_llm):

    with pytest.raises(ExplanationError):

        explainer_agent.explain(
            question="Show revenue.",
            plan=create_plan(),
            execution_result={}
        )

    mock_llm.assert_not_called()


def test_clarification_plan(mock_llm):

    plan = create_plan().model_copy(
        update={
            "needs_clarification": True,
            "clarification_question": "Which metric?"
        }
    )

    with pytest.raises(ExplanationError):

        explainer_agent.explain(
            question="Who is the best seller?",
            plan=plan,
            execution_result=create_grouped_result()
        )

    mock_llm.assert_not_called()


def test_unsupported_plan(mock_llm):

    plan = create_plan(
        metric=None,
        intent="unsupported"
    )

    with pytest.raises(ExplanationError):

        explainer_agent.explain(
            question="Delete all orders.",
            plan=plan,
            execution_result=create_grouped_result()
        )

    mock_llm.assert_not_called()