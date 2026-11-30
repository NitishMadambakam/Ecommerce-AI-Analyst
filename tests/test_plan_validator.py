from datetime import date

import pytest

from core.agent_schemas import QueryPlan
from core.plan_validator import plan_validator
from core.exceptions import PlanningError


def test_plan_validator():

    print("\n===== QUERY PLAN VALIDATOR TEST =====\n")

    # ==========================================
    # TEST 1: VALID AGGREGATION
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    result = plan_validator.validate(plan)

    assert result.metrics == ["total_orders"]
    assert result.required_tables == ["orders"]

    print("Valid Aggregation: PASS")

    # ==========================================
    # TEST 2: INVALID METRIC
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=["unknown_metric"],
        required_tables=["orders"]
    )

    with pytest.raises(PlanningError):

        plan_validator.validate(plan)

    print("Invalid Metric Rejection: PASS")

    # ==========================================
    # TEST 3: INVALID TABLE
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["unknown_table"]
    )

    with pytest.raises(PlanningError):

        plan_validator.validate(plan)

    print("Invalid Table Rejection: PASS")

    # ==========================================
    # TEST 4: INVALID COLUMN
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        dimensions=["customers.salary"]
    )

    with pytest.raises(PlanningError):

        plan_validator.validate(plan)

    print("Invalid Column Rejection: PASS")

    # ==========================================
    # TEST 5: AUTOMATIC TABLE EXPANSION
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=["revenue"],
        required_tables=["categories"],
        dimensions=["categories.category_name"]
    )

    result = plan_validator.validate(plan)

    assert set(result.required_tables) == {
        "orders",
        "order_items",
        "products",
        "categories"
    }

    print("Automatic Table Expansion: PASS")

    # ==========================================
    # TEST 6: VALID RANKING
    # ==========================================

    plan = QueryPlan(
        intent="ranking",
        metrics=["revenue"],
        dimensions=["categories.category_name"],
        limit=5,
        sort_order="DESC"
    )

    result = plan_validator.validate(plan)

    assert result.limit == 5
    assert result.sort_order == "DESC"

    print("Valid Ranking: PASS")

    # ==========================================
    # TEST 7: INVALID RANKING
    # ==========================================

    plan = QueryPlan(
        intent="ranking",
        metrics=["revenue"],
        dimensions=["categories.category_name"]
    )

    with pytest.raises(PlanningError):

        plan_validator.validate(plan)

    print("Invalid Ranking Rejection: PASS")

    # ==========================================
    # TEST 8: VALID TREND
    # ==========================================

    plan = QueryPlan(
        intent="trend",
        metrics=["revenue"],
        dimensions=["month"],
        sort_order="ASC",
        start_date=date(2026, 1, 1),
        end_date=date(2027, 1, 1)
    )

    result = plan_validator.validate(plan)

    assert "month" in result.dimensions

    assert set(result.required_tables) == {
        "orders",
        "order_items"
    }

    print("Valid Trend: PASS")

    # ==========================================
    # TEST 9: INVALID TREND
    # ==========================================

    plan = QueryPlan(
        intent="trend",
        metrics=["revenue"],
        dimensions=["categories.category_name"]
    )

    with pytest.raises(PlanningError):

        plan_validator.validate(plan)

    print("Invalid Trend Rejection: PASS")

    # ==========================================
    # TEST 10: INCOMPLETE DATE RANGE
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        start_date=date(2026, 10, 1)
    )

    with pytest.raises(PlanningError):

        plan_validator.validate(plan)

    print("Incomplete Date Range Rejection: PASS")

    # ==========================================
    # TEST 11: CLARIFICATION HANDLING
    # ==========================================

    plan = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question=(
            "Should performance be measured "
            "by revenue or profit?"
        )
    )

    result = plan_validator.validate(plan)

    assert result.needs_clarification is True

    print("Clarification Handling: PASS")

    # ==========================================
    # TEST 12: UNSUPPORTED REQUEST
    # ==========================================

    plan = QueryPlan(
        intent="unsupported"
    )

    result = plan_validator.validate(plan)

    assert result.intent == "unsupported"

    print("Unsupported Request Handling: PASS")

    # ==========================================
    # TEST 13: MULTIPLE METRICS
    # ==========================================

    plan = QueryPlan(
        intent="aggregation",
        metrics=[
            "revenue",
            "gross_profit"
        ],
        dimensions=[
            "categories.category_name"
        ]
    )

    result = plan_validator.validate(plan)

    assert len(result.metrics) == 2

    assert set(result.required_tables) == {
        "orders",
        "order_items",
        "products",
        "categories"
    }

    print("Multiple Metric Validation: PASS")

    # ==========================================
    # TEST 14: DETAIL QUERY
    # ==========================================

    plan = QueryPlan(
        intent="detail",
        required_tables=["products"],
        dimensions=["products.product_name"]
    )

    result = plan_validator.validate(plan)

    assert result.metrics == []
    assert result.required_tables == ["products"]

    print("Detail Query Validation: PASS")

    # ==========================================
    # TEST 15: INVALID PLAN OBJECT
    # ==========================================

    with pytest.raises(PlanningError):

        plan_validator.validate({})

    print("Invalid Plan Object Rejection: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_plan_validator()