import pytest

from core.agent_schemas import ExplanationResult

from core.explanation_validator import (
    explanation_validator
)

from core.exceptions import ExplanationError


# ==========================================
# TEST HELPERS
# ==========================================

def create_context(
    columns=None,
    rows=None,
    column_types=None,
    truncated=False,
    limitations=None
):

    if columns is None:

        columns = ["category", "revenue"]

    if rows is None:

        rows = [
            {
                "category": "Electronics",
                "revenue": "1500.50"
            },
            {
                "category": "Fashion",
                "revenue": "1000.75"
            }
        ]

    if column_types is None:

        column_types = {
            "category": "categorical",
            "revenue": "numeric"
        }

    return {
        "result": {
            "columns": columns,
            "rows": rows,
            "column_metadata": [
                {
                    "name": column,
                    "type": column_types.get(
                        column,
                        "unknown"
                    )
                }
                for column in columns
            ],
            "total_returned_rows": len(rows),
            "context_truncated": truncated
        },
        "limitations": limitations or []
    }


def create_explanation(**kwargs):

    data = {
        "answer": "Electronics has higher revenue.",
        "insights": [],
        "chart_type": "bar",
        "chart_title": "Revenue by Category",
        "x_axis": "category",
        "y_axis": "revenue",
        "limitations": []
    }

    data.update(kwargs)

    return ExplanationResult(**data)


# ==========================================
# 1. VALID RESPONSE
# ==========================================

def test_valid_response():

    result = explanation_validator.validate(
        create_explanation(),
        create_context()
    )

    assert result.chart_type == "bar"

    assert result.x_axis == "category"

    assert result.y_axis == "revenue"


def test_invalid_response_type():

    with pytest.raises(ExplanationError):

        explanation_validator.validate(
            {},
            create_context()
        )


def test_empty_answer():

    explanation = create_explanation(
        answer="   "
    )

    with pytest.raises(ExplanationError):

        explanation_validator.validate(
            explanation,
            create_context()
        )


# ==========================================
# 2. INSIGHT VALIDATION
# ==========================================

def test_maximum_insights():

    explanation = create_explanation(
        insights=[
            "Insight 1",
            "Insight 2",
            "Insight 3",
            "Insight 4"
        ]
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert len(result.insights) == 3


def test_duplicate_insights():

    explanation = create_explanation(
        insights=[
            "Insight 1",
            "Insight 1",
            "Insight 2"
        ]
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.insights == [
        "Insight 1",
        "Insight 2"
    ]


def test_empty_insights_removed():

    explanation = create_explanation(
        insights=[
            "",
            "   ",
            "Valid insight"
        ]
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.insights == [
        "Valid insight"
    ]


# ==========================================
# 3. CHART AXIS VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "x_axis,y_axis",
    [
        ("unknown_column", "revenue"),
        ("category", "unknown_column"),
        ("revenue", "revenue"),
        ("category", "category"),
        (None, "revenue"),
        ("category", None),
        ("customer_email", "revenue")
    ]
)
def test_invalid_chart_axes(x_axis, y_axis):

    explanation = create_explanation(
        x_axis=x_axis,
        y_axis=y_axis
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.chart_type == "table"

    assert result.x_axis is None

    assert result.y_axis is None


# ==========================================
# 4. KPI VALIDATION
# ==========================================

def test_valid_kpi():

    context = create_context(
        columns=["total_orders"],
        rows=[
            {"total_orders": 100000}
        ],
        column_types={
            "total_orders": "numeric"
        }
    )

    explanation = create_explanation(
        chart_type="kpi",
        x_axis=None,
        y_axis="total_orders"
    )

    result = explanation_validator.validate(
        explanation,
        context
    )

    assert result.chart_type == "kpi"


def test_invalid_kpi_multiple_rows():

    explanation = create_explanation(
        chart_type="kpi",
        x_axis=None,
        y_axis="revenue"
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.chart_type == "table"


# ==========================================
# 5. LINE CHART VALIDATION
# ==========================================

def test_valid_line_chart():

    context = create_context(
        columns=["month", "revenue"],
        rows=[
            {
                "month": "2025-01",
                "revenue": "1500.50"
            },
            {
                "month": "2025-02",
                "revenue": "2000.75"
            }
        ],
        column_types={
            "month": "period",
            "revenue": "numeric"
        }
    )

    explanation = create_explanation(
        chart_type="line",
        x_axis="month",
        y_axis="revenue"
    )

    result = explanation_validator.validate(
        explanation,
        context
    )

    assert result.chart_type == "line"


def test_invalid_line_chart():

    explanation = create_explanation(
        chart_type="line"
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.chart_type == "table"


# ==========================================
# 6. PIE CHART VALIDATION
# ==========================================

def test_valid_pie_chart():

    explanation = create_explanation(
        chart_type="pie"
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.chart_type == "pie"


@pytest.mark.parametrize(
    "values",
    [
        ["-100", "200"],
        ["0", "0"],
        [None, "200"],
        ["invalid", "200"]
    ]
)
def test_invalid_pie_values(values):

    context = create_context(
        rows=[
            {
                "category": "Electronics",
                "revenue": values[0]
            },
            {
                "category": "Fashion",
                "revenue": values[1]
            }
        ]
    )

    explanation = create_explanation(
        chart_type="pie"
    )

    result = explanation_validator.validate(
        explanation,
        context
    )

    assert result.chart_type == "table"


def test_truncated_pie_chart():

    context = create_context(
        truncated=True
    )

    explanation = create_explanation(
        chart_type="pie"
    )

    result = explanation_validator.validate(
        explanation,
        context
    )

    assert result.chart_type == "table"


# ==========================================
# 7. SCATTER CHART VALIDATION
# ==========================================

def test_valid_scatter_chart():

    context = create_context(
        columns=["unit_price", "quantity"],
        rows=[
            {
                "unit_price": "100.50",
                "quantity": 5
            },
            {
                "unit_price": "200.75",
                "quantity": 10
            }
        ],
        column_types={
            "unit_price": "numeric",
            "quantity": "numeric"
        }
    )

    explanation = create_explanation(
        chart_type="scatter",
        x_axis="unit_price",
        y_axis="quantity"
    )

    result = explanation_validator.validate(
        explanation,
        context
    )

    assert result.chart_type == "scatter"


def test_invalid_scatter_chart():

    explanation = create_explanation(
        chart_type="scatter"
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.chart_type == "table"


# ==========================================
# 8. CHART NORMALIZATION
# ==========================================

def test_table_axes_removed():

    explanation = create_explanation(
        chart_type="table"
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.x_axis is None

    assert result.y_axis is None


def test_none_chart_normalized():

    explanation = create_explanation(
        chart_type="none"
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.chart_title is None

    assert result.x_axis is None

    assert result.y_axis is None


def test_missing_chart_title():

    explanation = create_explanation(
        chart_title=None
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert result.chart_title == "Query Results"


def test_empty_results():

    context = create_context(
        rows=[]
    )

    result = explanation_validator.validate(
        create_explanation(),
        context
    )

    assert result.chart_type == "none"

    assert result.chart_title is None


# ==========================================
# 9. LIMITATION VALIDATION
# ==========================================

def test_mandatory_limitations_preserved():

    context = create_context(
        limitations=[
            "Only the first 50 rows are included."
        ]
    )

    result = explanation_validator.validate(
        create_explanation(),
        context
    )

    assert (
        "Only the first 50 rows are included."
        in result.limitations
    )


def test_limitations_merged():

    context = create_context(
        limitations=["Context was truncated."]
    )

    explanation = create_explanation(
        limitations=["Historical data only."]
    )

    result = explanation_validator.validate(
        explanation,
        context
    )

    assert result.limitations == [
        "Context was truncated.",
        "Historical data only."
    ]


def test_duplicate_limitations_removed():

    context = create_context(
        limitations=["Context was truncated."]
    )

    explanation = create_explanation(
        limitations=["Context was truncated."]
    )

    result = explanation_validator.validate(
        explanation,
        context
    )

    assert len(result.limitations) == 1


# ==========================================
# 10. ORIGINAL RESPONSE PRESERVED
# ==========================================

def test_original_response_not_modified():

    explanation = create_explanation(
        x_axis="invalid_column"
    )

    result = explanation_validator.validate(
        explanation,
        create_context()
    )

    assert explanation.chart_type == "bar"

    assert explanation.x_axis == "invalid_column"

    assert result.chart_type == "table"