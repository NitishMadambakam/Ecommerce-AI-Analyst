import json
import pytest

from core.agent_schemas import (
    QueryPlan,
    QueryExecutionResult
)

from core.result_context_builder import (
    result_context_builder
)


# ==========================================
# TEST HELPERS
# ==========================================

def create_plan():

    return QueryPlan(
        intent="aggregation",
        metrics=["revenue"],
        required_tables=[
            "orders",
            "order_items"
        ]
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
# 1. NUMERIC DETECTION
# ==========================================

@pytest.mark.parametrize(
    "value,expected",
    [
        (100, True),
        (25.75, True),
        ("125000.50", True),
        ("-250.75", True),
        ("0", True),
        ("Delivered", False),
        (None, False),
        (True, False),
        ("NaN", False),
        ("Infinity", False)
    ]
)
def test_numeric_detection(value, expected):

    assert (
        result_context_builder.is_numeric(value)
        == expected
    )


# ==========================================
# 2. COLUMN TYPE DETECTION
# ==========================================

@pytest.mark.parametrize(
    "values,expected",
    [
        ([100, 200, 300], "numeric"),

        (
            ["1250.50", "2500.75"],
            "numeric"
        ),

        (
            ["Electronics", "Fashion"],
            "categorical"
        ),

        (
            ["2026-10-01", "2026-10-02"],
            "date"
        ),

        (
            ["2026-10-01T10:30:00"],
            "date"
        ),

        (
            ["2025-01", "2025-02"],
            "period"
        ),

        ([True, False], "boolean"),

        ([None, None], "unknown"),

        ([100, None, 200], "numeric")
    ]
)
def test_column_type(values, expected):

    assert (
        result_context_builder.infer_column_type(
            values
        )
        == expected
    )


# ==========================================
# 3. SENSITIVE COLUMN DETECTION
# ==========================================

@pytest.mark.parametrize(
    "column,expected",
    [
        ("email", True),
        ("customer_email", True),
        ("first_name", True),
        ("Customer Name", True),
        ("phone_number", True),
        ("customer_id", True),
        ("revenue", False),
        ("category_name", False),
        ("total_orders", False),
        ("warehouse_name", False)
    ]
)
def test_sensitive_columns(column, expected):

    assert (
        result_context_builder.is_sensitive_column(
            column
        )
        == expected
    )


# ==========================================
# 4. SINGLE KPI CONTEXT
# ==========================================

def test_single_kpi_context():

    result = create_result(
        ["revenue"],
        [
            {"revenue": "1250000.75"}
        ]
    )

    context = result_context_builder.build_context(
        question="What is the total revenue?",
        plan=create_plan(),
        execution_result=result
    )

    assert context["result"]["context_row_count"] == 1

    assert context["result"]["rows"][0]["revenue"] == (
        "1250000.75"
    )

    assert context["metric_context"]

    assert context["result"]["context_truncated"] is False


# ==========================================
# 5. CONTEXT ROW LIMIT
# ==========================================

def test_context_row_limit():

    rows = [
        {
            "order_id": index,
            "revenue": "1000.50"
        }
        for index in range(100)
    ]

    result = create_result(
        ["order_id", "revenue"],
        rows
    )

    context = result_context_builder.build_context(
        question="Show order revenue.",
        plan=create_plan(),
        execution_result=result
    )

    assert context["result"]["total_returned_rows"] == 100

    assert context["result"]["context_row_count"] == 50

    assert context["result"]["context_truncated"] is True

    assert context["limitations"]

    # Original result must remain unchanged

    assert len(result.rows) == 100


# ==========================================
# 6. SENSITIVE COLUMN REMOVAL
# ==========================================

def test_sensitive_column_removal():

    result = create_result(
        ["email", "customer_name", "revenue"],
        [
            {
                "email": "customer@example.com",
                "customer_name": "Test Customer",
                "revenue": "1500.50"
            }
        ]
    )

    context = result_context_builder.build_context(
        question="Show customer revenue.",
        plan=create_plan(),
        execution_result=result
    )

    assert context["result"]["columns"] == [
        "revenue"
    ]

    assert context["result"]["rows"] == [
        {"revenue": "1500.50"}
    ]

    assert "email" in (
        context["result"]["excluded_columns"]
    )

    formatted = result_context_builder.format_context(
        context
    )

    assert "customer@example.com" not in formatted

    assert "Test Customer" not in formatted

    # Original result remains unchanged

    assert "email" in result.rows[0]


# ==========================================
# 7. EMPTY RESULTS
# ==========================================

def test_empty_results():

    result = create_result(
        ["revenue"],
        []
    )

    context = result_context_builder.build_context(
        question="Show revenue.",
        plan=create_plan(),
        execution_result=result
    )

    assert context["result"]["context_row_count"] == 0

    assert context["result"]["rows"] == []

    assert context["limitations"]


# ==========================================
# 8. FAILED EXECUTION
# ==========================================

def test_failed_execution():

    result = QueryExecutionResult(
        success=False,
        columns=[],
        rows=[],
        row_count=0,
        execution_time_seconds=0.01,
        error="Query execution failed."
    )

    with pytest.raises(ValueError):

        result_context_builder.build_context(
            question="Show revenue.",
            plan=create_plan(),
            execution_result=result
        )


# ==========================================
# 9. COLUMN METADATA
# ==========================================

def test_column_metadata():

    metadata = (
        result_context_builder.build_column_metadata(
            columns=["category", "revenue"],
            rows=[
                {
                    "category": "Electronics",
                    "revenue": "1500.50"
                },
                {
                    "category": "Fashion",
                    "revenue": None
                }
            ]
        )
    )

    assert metadata[0]["type"] == "categorical"

    assert metadata[1]["type"] == "numeric"

    assert metadata[1]["null_count"] == 1


# ==========================================
# 10. JSON COMPATIBILITY
# ==========================================

def test_json_compatibility():

    result = create_result(
        ["revenue"],
        [{"revenue": "1500000.75"}]
    )

    context = result_context_builder.build_context(
        question="Show total revenue.",
        plan=create_plan(),
        execution_result=result
    )

    formatted = result_context_builder.format_context(
        context
    )

    decoded = json.loads(formatted)

    assert decoded == context