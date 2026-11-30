from database.schema_extractor import extract_schema


def test_relationships():

    schema = extract_schema()

    print("\n===== DATABASE RELATIONSHIP TEST =====\n")

    total_primary_keys = 0
    total_foreign_keys = 0

    actual_relationships = set()

    for table_name, metadata in schema.items():

        print("=" * 60)
        print(f"Table: {table_name}")

        # Primary keys
        primary_keys = metadata["primary_keys"]

        print(f"Primary Keys: {primary_keys}")

        assert primary_keys, (
            f"No primary key found in {table_name}"
        )

        total_primary_keys += 1

        # Foreign keys
        foreign_keys = metadata["foreign_keys"]

        if foreign_keys:

            print("Foreign Keys:")

            for fk in foreign_keys:

                total_foreign_keys += 1

                referenced_table = fk["referenced_table"]

                assert referenced_table in schema

                for source, target in zip(
                    fk["columns"],
                    fk["referenced_columns"]
                ):

                    print(
                        f"  {table_name}.{source} "
                        f"-> {referenced_table}.{target}"
                    )

                    actual_relationships.add((
                        table_name,
                        source,
                        referenced_table,
                        target
                    ))

        else:

            print("Foreign Keys: None")

        # Unique constraints
        unique_constraints = metadata["unique_constraints"]

        if unique_constraints:

            print("Unique Constraints:")

            for constraint in unique_constraints:

                print(f"  {constraint['columns']}")

        # ENUM values
        for column in metadata["columns"]:

            if column["enum_values"]:

                print(
                    f"ENUM - {column['name']}: "
                    f"{column['enum_values']}"
                )

    # ==========================================
    # VALIDATE EXPECTED RELATIONSHIPS
    # ==========================================

    expected_relationships = {

        ("products", "category_id",
         "categories", "category_id"),

        ("products", "seller_id",
         "sellers", "seller_id"),

        ("orders", "customer_id",
         "customers", "customer_id"),

        ("order_items", "order_id",
         "orders", "order_id"),

        ("order_items", "product_id",
         "products", "product_id"),

        ("payments", "order_id",
         "orders", "order_id"),

        ("returns", "order_item_id",
         "order_items", "order_item_id"),

        ("inventory", "product_id",
         "products", "product_id"),

        ("inventory", "warehouse_id",
         "warehouses", "warehouse_id")
    }

    missing_relationships = (
        expected_relationships - actual_relationships
    )

    assert not missing_relationships, (
        f"Missing relationships: {missing_relationships}"
    )

    assert total_primary_keys == 10
    assert total_foreign_keys == 9

    print("\n" + "=" * 60)

    print(f"Total Tables: {len(schema)}")
    print(f"Total Primary Keys: {total_primary_keys}")
    print(f"Total Foreign Keys: {total_foreign_keys}")

    print("\nPrimary Key Extraction: PASS")
    print("Foreign Key Extraction: PASS")
    print("Relationship Validation: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_relationships()