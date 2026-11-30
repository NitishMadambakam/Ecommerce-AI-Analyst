from tests.test_planner_live import (
    compare_dimensions,
    evaluate_plan
)

from core.agent_schemas import QueryPlan


def test_planner_evaluation():

    print("\n===== PLANNER EVALUATION TEST =====\n")

    # TEST 1: Exact dimension match

    assert compare_dimensions(
        ["sellers.seller_name"],
        ["sellers.seller_name"]
    )

    print("Exact Dimension Match: PASS")

    # TEST 2: Additional primary key

    assert compare_dimensions(
        [
            "sellers.seller_id",
            "sellers.seller_name"
        ],
        ["sellers.seller_name"]
    )

    print("Additional Primary Key: PASS")

    # TEST 3: Unexpected dimension

    assert not compare_dimensions(
        [
            "sellers.seller_name",
            "sellers.city"
        ],
        ["sellers.seller_name"]
    )

    print("Unexpected Dimension Rejection: PASS")

    # TEST 4: Missing expected dimension

    assert not compare_dimensions(
        ["sellers.seller_id"],
        ["sellers.seller_name"]
    )

    print("Missing Dimension Rejection: PASS")

    # TEST 5: Category primary key

    assert compare_dimensions(
        [
            "categories.category_id",
            "categories.category_name"
        ],
        ["categories.category_name"]
    )

    print("Category Primary Key: PASS")

    # TEST 6: Unrelated table dimension

    assert not compare_dimensions(
        [
            "categories.category_name",
            "products.product_id"
        ],
        ["categories.category_name"]
    )

    print("Unrelated Dimension Rejection: PASS")

    # TEST 7: Time dimension

    assert compare_dimensions(
        ["month"],
        ["month"]
    )

    assert not compare_dimensions(
        ["month", "year"],
        ["month"]
    )

    print("Time Dimension Validation: PASS")

    # TEST 8: Valid complete plan

    plan = QueryPlan(
        intent="ranking",
        metrics=["revenue"],
        dimensions=[
            "sellers.seller_id",
            "sellers.seller_name"
        ],
        limit=3,
        sort_order="ASC"
    )

    expected = {
        "intent": "ranking",
        "metrics": ["revenue"],
        "dimensions": [
            "sellers.seller_name"
        ],
        "filters": [],
        "limit": 3,
        "sort_order": "ASC"
    }

    errors = evaluate_plan(plan, expected)

    assert errors == []

    print("Complete Plan Evaluation: PASS")

    # TEST 9: Incorrect intent

    errors = evaluate_plan(
        plan,
        {"intent": "aggregation"}
    )

    assert len(errors) == 1

    print("Incorrect Intent Detection: PASS")

    # TEST 10: Unnecessary filters

    filtered_plan = plan.model_copy(
        update={
            "filters": [
                "orders.order_status = Delivered"
            ]
        }
    )

    errors = evaluate_plan(
        filtered_plan,
        {"filters": []}
    )

    assert len(errors) == 1

    print("Unnecessary Filter Detection: PASS")

    # TEST 11: Missing clarification

    errors = evaluate_plan(
        plan,
        {"needs_clarification": True}
    )

    assert errors

    print("Missing Clarification Detection: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_planner_evaluation()