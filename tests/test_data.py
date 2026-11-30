import pandas as pd
from sqlalchemy import text
from database.connection import get_engine

engine = get_engine()

expected_counts = {
    "categories": 20,
    "customers": 10000,
    "sellers": 200,
    "products": 2000,
    "warehouses": 10,
    "orders": 100000,
    "order_items": 300000,
    "payments": 100000,
    "returns": 15000,
    "inventory": 20000
}


def validate_counts():

    results = []

    with engine.connect() as connection:

        for table, expected in expected_counts.items():

            actual = connection.execute(
                text(f"SELECT COUNT(*) FROM `{table}`")
            ).scalar()

            if table == "order_items":
                passed = abs(actual - expected) <= 5000
            else:
                passed = actual == expected

            results.append({
                "Table": table,
                "Expected": expected,
                "Actual": actual,
                "Status": "PASS" if passed else "FAIL"
            })

    df = pd.DataFrame(results)

    print("\n===== TABLE COUNT VALIDATION =====\n")
    print(df.to_string(index=False))

    print(f"\nTotal Records: {df['Actual'].sum():,}")


def validate_integrity():

    queries = {
        "Orders before customer registration": """
            SELECT COUNT(*)
            FROM orders o
            JOIN customers c
                ON o.customer_id = c.customer_id
            WHERE DATE(o.order_date) < c.registration_date
        """,

        "Products purchased before creation": """
            SELECT COUNT(*)
            FROM order_items oi
            JOIN orders o
                ON oi.order_id = o.order_id
            JOIN products p
                ON oi.product_id = p.product_id
            WHERE DATE(o.order_date) < p.created_date
        """,

        "Orders without items": """
            SELECT COUNT(*)
            FROM orders o
            LEFT JOIN order_items oi
                ON o.order_id = oi.order_id
            WHERE oi.order_item_id IS NULL
        """,

        "Orders without payments": """
            SELECT COUNT(*)
            FROM orders o
            LEFT JOIN payments p
                ON o.order_id = p.order_id
            WHERE p.payment_id IS NULL
        """,

        "Invalid delivery dates": """
            SELECT COUNT(*)
            FROM orders
            WHERE delivery_date <= order_date
        """,

        "Invalid return quantities": """
            SELECT COUNT(*)
            FROM returns r
            JOIN order_items oi
                ON r.order_item_id = oi.order_item_id
            WHERE r.return_quantity > oi.quantity
        """,

        "Invalid return dates": """
            SELECT COUNT(*)
            FROM returns r
            JOIN order_items oi
                ON r.order_item_id = oi.order_item_id
            JOIN orders o
                ON oi.order_id = o.order_id
            WHERE o.delivery_date IS NULL
               OR r.return_date <= o.delivery_date
               OR r.return_date >
                   DATE_ADD(o.delivery_date, INTERVAL 30 DAY)
        """,

        "Negative inventory": """
            SELECT COUNT(*)
            FROM inventory
            WHERE stock_quantity < 0
        """
    }

    results = []

    with engine.connect() as connection:

        for name, query in queries.items():

            invalid_count = connection.execute(
                text(query)
            ).scalar()

            results.append({
                "Validation": name,
                "Invalid Records": invalid_count,
                "Status": "PASS" if invalid_count == 0 else "FAIL"
            })

    df = pd.DataFrame(results)

    print("\n===== DATA INTEGRITY VALIDATION =====\n")
    print(df.to_string(index=False))


if __name__ == "__main__":

    try:
        validate_counts()
        validate_integrity()

    finally:
        engine.dispose()