from database.schema_extractor import extract_schema


def test_schema_extraction():

    print("\n===== SCHEMA EXTRACTION TEST =====\n")

    schema = extract_schema()

    expected_tables = {
        "customers",
        "categories",
        "sellers",
        "products",
        "orders",
        "order_items",
        "payments",
        "returns",
        "warehouses",
        "inventory"
    }

    actual_tables = set(schema.keys())

    missing_tables = expected_tables - actual_tables

    assert not missing_tables, (
        f"Missing tables: {missing_tables}"
    )

    print(f"Total Tables: {len(schema)}")

    total_columns = 0

    for table_name, metadata in schema.items():

        print("\n" + "=" * 60)

        print(f"Table: {table_name}")

        print(
            f"Column Count: {metadata['column_count']}"
        )

        print("-" * 60)

        assert metadata["column_count"] > 0

        total_columns += metadata["column_count"]

        for column in metadata["columns"]:

            print(
                f"{column['name']:<25} "
                f"{column['data_type']:<25} "
                f"Nullable: {column['nullable']}"
            )

    print("\n" + "=" * 60)

    print(f"Total Tables: {len(schema)}")
    print(f"Total Columns: {total_columns}")

    print("Table Discovery Test: PASS")
    print("Column Extraction Test: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_schema_extraction()