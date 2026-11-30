from datetime import date

import pytest

from pydantic import ValidationError

from backend.schemas.request import AnalyticsRequest

from backend.schemas.response import (
    AnalyticsResponse,
    AnalyticsData,
    AnalyticsPerformance,
    AnalyticsUsage,
    ChartRecommendation
)


# ==========================================
# REQUEST TESTS
# ==========================================

def test_valid_request():

    request = AnalyticsRequest(
        question="What are the total orders?"
    )

    assert request.question == (
        "What are the total orders?"
    )

    assert request.max_sql_retries == 2

    assert request.reference_date is None


def test_question_whitespace():

    request = AnalyticsRequest(
        question="   Total orders   "
    )

    assert request.question == "Total orders"


@pytest.mark.parametrize(
    "question",
    [
        "",
        " ",
        "   ",
        None,
        123,
        "a" * 2001
    ]
)
def test_invalid_question(question):

    with pytest.raises(ValidationError):

        AnalyticsRequest(
            question=question
        )


@pytest.mark.parametrize(
    "retries",
    [-1, 4, 10, 1.5, True, "2"]
)
def test_invalid_retries(retries):

    with pytest.raises(ValidationError):

        AnalyticsRequest(
            question="Total orders",
            max_sql_retries=retries
        )


@pytest.mark.parametrize(
    "retries",
    [0, 1, 2, 3]
)
def test_valid_retries(retries):

    request = AnalyticsRequest(
        question="Total orders",
        max_sql_retries=retries
    )

    assert request.max_sql_retries == retries


def test_reference_date():

    request = AnalyticsRequest(
        question="Total orders last month",
        reference_date="2026-11-28"
    )

    assert request.reference_date == date(
        2026, 11, 28
    )


def test_invalid_reference_date():

    with pytest.raises(ValidationError):

        AnalyticsRequest(
            question="Total orders",
            reference_date="invalid-date"
        )


def test_unknown_request_field():

    with pytest.raises(ValidationError):

        AnalyticsRequest(
            question="Total orders",
            unknown_field="test"
        )


# ==========================================
# RESPONSE TESTS
# ==========================================

def test_success_response():

    response = AnalyticsResponse(
        request_id="test-001",
        question="Total orders",
        status="success",
        message="Completed.",
        answer="Total orders: 100,000.",
        data=AnalyticsData(
            columns=["total_orders"],
            rows=[
                {"total_orders": 100000}
            ],
            row_count=1
        ),
        chart=ChartRecommendation(
            chart_type="kpi",
            y_axis="total_orders"
        )
    )

    assert response.status == "success"

    assert response.data.row_count == 1

    assert response.chart.chart_type == "kpi"


def test_default_response_values():

    response = AnalyticsResponse(
        request_id="test-002",
        question="Total orders",
        status="success",
        message="Completed."
    )

    assert response.insights == []

    assert response.warnings == []

    assert response.limitations == []

    assert response.chart.chart_type == "none"

    assert response.usage.total_tokens == 0


def test_clarification_response():

    response = AnalyticsResponse(
        request_id="test-003",
        question="Who is the best seller?",
        status="clarification",
        message="Clarification required.",
        clarification_question=(
            "Best seller by revenue or units sold?"
        )
    )

    assert response.status == "clarification"

    assert response.data is None

    assert response.clarification_question is not None


def test_invalid_response_status():

    with pytest.raises(ValidationError):

        AnalyticsResponse(
            request_id="test-004",
            question="Total orders",
            status="invalid",
            message="Test."
        )


def test_invalid_chart_type():

    with pytest.raises(ValidationError):

        ChartRecommendation(
            chart_type="invalid"
        )


def test_negative_row_count():

    with pytest.raises(ValidationError):

        AnalyticsData(
            row_count=-1
        )


def test_negative_performance():

    with pytest.raises(ValidationError):

        AnalyticsPerformance(
            total_seconds=-1
        )


def test_negative_token_usage():

    with pytest.raises(ValidationError):

        AnalyticsUsage(
            total_tokens=-100
        )


def test_response_serialization():

    response = AnalyticsResponse(
        request_id="test-005",
        question="Total orders",
        status="success",
        message="Completed."
    )

    serialized = response.model_dump_json()

    restored = AnalyticsResponse.model_validate_json(
        serialized
    )

    assert restored == response


def test_independent_default_values():

    first = AnalyticsResponse(
        request_id="test-006",
        question="Total orders",
        status="success",
        message="Completed."
    )

    second = AnalyticsResponse(
        request_id="test-007",
        question="Total orders",
        status="success",
        message="Completed."
    )

    first.warnings.append("Test warning.")

    assert second.warnings == []