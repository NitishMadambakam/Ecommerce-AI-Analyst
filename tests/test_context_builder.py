from datetime import date

import pytest

from core.context_builder import context_builder

from core.schema_registry import schema_registry

from core.business_registry import business_registry


def test_context_builder():

    print("\n===== CONTEXT BUILDER TEST =====\n")

    # ==========================================
    # TEST 1: TABLE CATALOG
    # ==========================================

    table_catalog = (
        context_builder.build_table_catalog()
    )

    tables = schema_registry.get_tables()

    assert len(tables) == 10

    for table in tables:

        assert f"Table: {table}\n" in table_catalog

    assert "order_id" in table_catalog

    assert "customer_id" in table_catalog

    assert (
        "orders(customer_id) -> customers(customer_id)"
        in table_catalog
    )

    print("Table Catalog: PASS")

    # ==========================================
    # TEST 2: METRIC CATALOG
    # ==========================================

    metric_catalog = (
        context_builder.build_metric_catalog()
    )

    metrics = business_registry.get_metrics()

    assert len(metrics) == 20

    for metric in metrics:

        assert (
            f"Metric Key: {metric}\n"
            in metric_catalog
        )

    print("Metric Catalog: PASS")

    # ==========================================
    # TEST 3: DATE CONTEXT
    # ==========================================

    date_context = (
        context_builder.build_date_context(
            reference_date=date(2026, 11, 28)
        )
    )

    assert "2026-11-28" in date_context

    assert "Asia/Kolkata" in date_context

    assert "Start Date: Inclusive" in date_context

    assert "End Date: Exclusive" in date_context

    print("Date Context: PASS")

    # ==========================================
    # TEST 4: PLANNER CONTEXT
    # ==========================================

    planner_context = (
        context_builder.build_planner_context()
    )

    expected_keys = {
        "table_catalog",
        "metric_catalog",
        "business_rules",
        "date_context"
    }

    assert set(planner_context.keys()) == expected_keys

    for value in planner_context.values():

        assert value

    print("Planner Context: PASS")

    # ==========================================
    # TEST 5: SIMPLE SQL CONTEXT
    # ==========================================

    sql_context = context_builder.build_sql_context(
        table_names=["orders"],
        metric_keys=["total_orders"]
    )

    assert sql_context["required_tables"] == [
        "orders"
    ]

    assert sql_context["sql_dialect"] == "MySQL"

    assert "order_id" in sql_context["schema_context"]

    print("Simple SQL Context: PASS")

    # ==========================================
    # TEST 6: AUTOMATIC JOIN TABLE EXPANSION
    # ==========================================

    revenue_context = (
        context_builder.build_sql_context(
            table_names=["categories"],
            metric_keys=["revenue"]
        )
    )

    expected_tables = {
        "orders",
        "order_items",
        "products",
        "categories"
    }

    assert set(
        revenue_context["required_tables"]
    ) == expected_tables

    print("Automatic Join Table Expansion: PASS")

    # ==========================================
    # TEST 7: RELEVANT SCHEMA ONLY
    # ==========================================

    assert "TABLE: warehouses" not in (
        revenue_context["schema_context"]
    )

    assert "TABLE: inventory" not in (
        revenue_context["schema_context"]
    )

    assert "TABLE: payments" not in (
        revenue_context["schema_context"]
    )

    print("Relevant Schema Filtering: PASS")

    # ==========================================
    # TEST 8: MULTIPLE METRICS
    # ==========================================

    multiple_context = (
        context_builder.build_sql_context(
            table_names=["categories"],
            metric_keys=[
                "revenue",
                "gross_profit"
            ]
        )
    )

    assert set(
        multiple_context["required_tables"]
    ) == expected_tables

    print("Multiple Metric Context: PASS")

    # ==========================================
    # TEST 9: INVALID TABLE AND METRIC
    # ==========================================

    with pytest.raises(ValueError):

        context_builder.build_sql_context(
            table_names=["unknown_table"],
            metric_keys=["revenue"]
        )

    with pytest.raises(ValueError):

        context_builder.build_sql_context(
            table_names=["orders"],
            metric_keys=["unknown_metric"]
        )

    print("Invalid Table and Metric Rejection: PASS")

    # ==========================================
    # TEST 10: CONTEXT FORMATTING
    # ==========================================

    formatted_context = (
        context_builder.format_context(
            planner_context
        )
    )

    assert "===== TABLE CATALOG =====" in formatted_context

    assert "===== METRIC CATALOG =====" in formatted_context

    assert "===== BUSINESS RULES =====" in formatted_context

    assert "===== DATE CONTEXT =====" in formatted_context

    print("Context Formatting: PASS")

    # ==========================================
    # DISPLAY SUMMARY
    # ==========================================

    print("\n===== CONTEXT SUMMARY =====\n")

    print(f"Available Tables: {len(tables)}")

    print(f"Available Metrics: {len(metrics)}")

    print(
        f"Planner Context Characters: "
        f"{len(formatted_context)}"
    )

    print(
        f"Relevant Tables for Revenue by Category: "
        f"{revenue_context['required_tables']}"
    )

    print(
        f"Relevant Table Count: "
        f"{len(revenue_context['required_tables'])}"
    )

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_context_builder()