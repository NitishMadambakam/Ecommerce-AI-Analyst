import time

from core.schema_registry import SchemaRegistry


def test_schema_registry():

    registry = SchemaRegistry()

    print("\n===== SCHEMA REGISTRY TEST =====\n")

    # ==========================================
    # TEST 1: SCHEMA LOADING
    # ==========================================

    start = time.perf_counter()

    schema = registry.load_schema()

    first_load = time.perf_counter() - start

    assert len(schema) == 10

    print(f"Total Tables: {len(schema)}")
    print(f"Initial Load: {first_load:.6f} seconds")
    print("Schema Loading: PASS")

    # ==========================================
    # TEST 2: CACHE
    # ==========================================

    start = time.perf_counter()

    cached_schema = registry.load_schema()

    cached_load = time.perf_counter() - start

    assert schema is cached_schema

    print(f"\nCached Load: {cached_load:.6f} seconds")
    print("Schema Cache: PASS")

    # ==========================================
    # TEST 3: TABLE VALIDATION
    # ==========================================

    assert registry.table_exists("customers")

    assert registry.table_exists("orders")

    assert not registry.table_exists("employees")

    print("\nTable Validation: PASS")

    # ==========================================
    # TEST 4: COLUMN VALIDATION
    # ==========================================

    assert registry.column_exists(
        "customers",
        "customer_id"
    )

    assert registry.column_exists(
        "orders",
        "order_date"
    )

    assert not registry.column_exists(
        "customers",
        "salary"
    )

    print("Column Validation: PASS")

    # ==========================================
    # TEST 5: RELEVANT SCHEMA
    # ==========================================

    relevant_schema = registry.get_relevant_schema(
        ["customers", "orders"]
    )

    assert len(relevant_schema) == 2

    print("\nRelevant Tables:")
    print(list(relevant_schema.keys()))

    print("Relevant Schema Selection: PASS")

    # ==========================================
    # TEST 6: DIRECT JOIN PATH
    # ==========================================

    direct_path = registry.find_join_path(
        "customers",
        "orders"
    )

    assert direct_path == [
        "customers",
        "orders"
    ]

    print("\nDirect JOIN Path:")
    print(" -> ".join(direct_path))

    print("Direct JOIN Discovery: PASS")

    # ==========================================
    # TEST 7: INDIRECT JOIN PATH
    # ==========================================

    indirect_path = registry.find_join_path(
        "customers",
        "categories"
    )

    assert indirect_path == [
        "customers",
        "orders",
        "order_items",
        "products",
        "categories"
    ]

    print("\nIndirect JOIN Path:")
    print(" -> ".join(indirect_path))

    print("Indirect JOIN Discovery: PASS")

    # ==========================================
    # TEST 8: TABLE EXPANSION
    # ==========================================

    expanded_tables = registry.expand_related_tables(
        ["customers", "categories"]
    )

    expected_tables = {
        "customers",
        "orders",
        "order_items",
        "products",
        "categories"
    }

    assert set(expanded_tables) == expected_tables

    print("\nExpanded Tables:")
    print(expanded_tables)

    print("Automatic Table Expansion: PASS")

    # ==========================================
    # TEST 9: LLM SCHEMA CONTEXT
    # ==========================================

    context = registry.generate_schema_context(
        ["customers", "orders"]
    )

    assert "TABLE: customers" in context
    assert "TABLE: orders" in context
    assert "TABLE: inventory" not in context

    assert (
        "orders(customer_id) -> customers(customer_id)"
        in context
    )

    assert "Delivered" in context

    print("\n===== GENERATED LLM CONTEXT =====\n")

    print(context)

    print("Schema Context Generation: PASS")

    # ==========================================
    # TEST 10: SCHEMA REFRESH
    # ==========================================

    refreshed_schema = registry.refresh_schema()

    assert refreshed_schema is not cached_schema

    assert len(refreshed_schema) == 10

    print("\nSchema Refresh: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_schema_registry()