from sqlalchemy import text

from core.query_limiter import apply_row_limit
from database.connection import get_readonly_engine


def test_query_limiter():

    test_cases = [
        "SELECT * FROM customers",

        "SELECT * FROM customers LIMIT 10",

        "SELECT * FROM customers LIMIT 5000",

        "SELECT COUNT(*) FROM orders",

        """
        SELECT city, COUNT(*) AS total_customers
        FROM customers
        GROUP BY city
        """,

        """
        SELECT *
        FROM products
        LIMIT 20 OFFSET 100
        """,

        """
        SELECT *
        FROM customers
        ORDER BY registration_date DESC
        """
    ]

    engine = get_readonly_engine()

    try:

        print("\n===== QUERY LIMITER TEST =====\n")

        with engine.connect() as connection:

            for index, sql in enumerate(test_cases, 1):

                limited_sql = apply_row_limit(
                    sql,
                    max_rows=1000
                )

                rows = connection.execute(
                    text(limited_sql)
                ).fetchall()

                row_count = len(rows)

                print(f"\nTest Case: {index}")
                print(f"Original SQL: {sql.strip()}")
                print(f"Modified SQL: {limited_sql}")
                print(f"Returned Rows: {row_count}")

                assert row_count <= 1000

                print("Status: PASS")

        print("\n===== ALL TESTS PASSED =====")

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_query_limiter()