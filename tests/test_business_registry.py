from core.business_registry import business_registry
from core.schema_registry import schema_registry


def test_business_registry():

    print("\n===== BUSINESS REGISTRY TEST =====\n")

    # Test 1: Metric loading

    metrics = business_registry.get_metrics()

    assert len(metrics) == 20

    print(f"Total Metrics: {len(metrics)}")
    print("Metric Loading: PASS")

    # Test 2: Metric validation

    assert business_registry.metric_exists("revenue")

    assert business_registry.metric_exists("gross_profit")

    assert not business_registry.metric_exists("employee_salary")

    print("Metric Validation: PASS")

    # Test 3: Metric catalog

    catalog = business_registry.get_metric_catalog()

    assert len(catalog) == 20

    print("Metric Catalog: PASS")

    # Test 4: Required tables

    tables = business_registry.get_required_tables(
        ["revenue", "net_revenue"]
    )

    assert set(tables) == {
        "orders",
        "order_items",
        "returns"
    }

    print(f"\nRequired Tables: {tables}")
    print("Required Table Extraction: PASS")

    # Test 5: Validate tables against live schema

    for metric_key in metrics:

        metric = business_registry.get_metric(
            metric_key
        )

        for table_name in metric["tables"]:

            assert schema_registry.table_exists(
                table_name
            ), (
                f"Invalid table {table_name} "
                f"in metric {metric_key}"
            )

    print("Database Table Validation: PASS")

    # Test 6: Metric context

    context = business_registry.generate_metric_context(
        ["revenue", "average_order_value"]
    )

    assert "METRIC: Revenue" in context

    assert "METRIC: Average Order Value" in context

    assert "Delivered" in context

    assert "METRIC: Total Stock" not in context

    print("\n===== GENERATED METRIC CONTEXT =====\n")

    print(context)

    print("Metric Context Generation: PASS")

    # Test 7: Business rules

    rules = business_registry.generate_business_rules()

    assert "Indian Rupees" in rules

    assert "NULLIF" in rules

    assert "shipping charges" in rules

    print("Business Rules Generation: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_business_registry()