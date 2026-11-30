import os

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database.connection import get_readonly_engine
from core.query_limiter import apply_row_limit
from core.schema_registry import schema_registry


def test_database_permissions():

    print("\n===== DATABASE PERMISSIONS =====\n")

    engine = get_readonly_engine()

    try:

        with engine.connect() as connection:

            # Verify connected user
            current_user = connection.execute(
                text("SELECT CURRENT_USER()")
            ).scalar()

            print(f"Connected User: {current_user}")

            expected_user = os.getenv("DB_READONLY_USER")

            assert current_user.split("@")[0] == expected_user

            print("Read-only User Verification: PASS")

            # Test SELECT
            total_orders = connection.execute(
                text("SELECT COUNT(*) FROM orders")
            ).scalar()

            assert total_orders == 100000

            print("SELECT Permission: PASS")

            # Verify granted privileges
            grants = connection.execute(
                text("SHOW GRANTS")
            ).scalars().all()

            print("\nCurrent Grants:")

            for grant in grants:

                print(grant)

            assert any(
                "GRANT SELECT ON" in grant.upper()
                for grant in grants
            )

            assert all(
                grant.upper().startswith("GRANT USAGE ON")
                or grant.upper().startswith("GRANT SELECT ON")
                for grant in grants
            )

            assert not any(
                "WITH GRANT OPTION" in grant.upper()
                for grant in grants
            )

            print("Privilege Verification: PASS")

            # Non-destructive write permission tests
            blocked_queries = {

                "INSERT": """
                    INSERT INTO categories (
                        category_name
                    )
                    SELECT 'Security Test'
                    WHERE 1 = 0
                """,

                "UPDATE": """
                    UPDATE customers
                    SET first_name = first_name
                    WHERE 1 = 0
                """,

                "DELETE": """
                    DELETE FROM customers
                    WHERE 1 = 0
                """
            }

            for operation, sql in blocked_queries.items():

                try:

                    connection.execute(text(sql))

                    connection.rollback()

                    raise AssertionError(
                        f"{operation} was unexpectedly allowed."
                    )

                except DBAPIError as error:

                    connection.rollback()

                    error_code = error.orig.args[0]

                    if error_code != 1142:
                        raise

                    print(f"{operation} Protection: PASS")

    finally:

        engine.dispose()


def test_query_restrictions():

    print("\n===== QUERY RESTRICTIONS =====\n")

    blocked_queries = {

        "INSERT": """
            INSERT INTO categories (category_name)
            VALUES ('Test')
        """,

        "UPDATE": """
            UPDATE customers
            SET first_name = 'Test'
        """,

        "DELETE": """
            DELETE FROM customers
        """,

        "DROP": """
            DROP TABLE customers
        """,

        "CREATE": """
            CREATE TABLE test_table (id INT)
        """,

        "ALTER": """
            ALTER TABLE customers ADD test_column INT
        """,

        "TRUNCATE": """
            TRUNCATE TABLE customers
        """,

        "Multiple Statements": """
            SELECT * FROM customers;
            DELETE FROM customers;
        """
    }

    for operation, sql in blocked_queries.items():

        try:

            apply_row_limit(sql)

        except ValueError:

            print(f"{operation} Rejection: PASS")

        else:

            raise AssertionError(
                f"{operation} was unexpectedly accepted."
            )


def test_schema_validation():

    print("\n===== SCHEMA VALIDATION =====\n")

    assert schema_registry.table_exists("customers")

    print("Valid Table: PASS")

    assert not schema_registry.table_exists("employees")

    print("Invalid Table Rejection: PASS")

    assert schema_registry.column_exists(
        "customers",
        "customer_id"
    )

    print("Valid Column: PASS")

    assert not schema_registry.column_exists(
        "customers",
        "salary"
    )

    print("Invalid Column Rejection: PASS")


def test_execution_limits():

    print("\n===== EXECUTION LIMITS =====\n")

    engine = get_readonly_engine()

    max_rows = int(
        os.getenv("DB_MAX_ROWS", 1000)
    )

    expected_timeout = int(
        os.getenv("DB_QUERY_TIMEOUT_MS", 10000)
    )

    try:

        with engine.connect() as connection:

            # Test configured row limit
            sql = apply_row_limit(
                "SELECT * FROM customers"
            )

            rows = connection.execute(
                text(sql)
            ).fetchall()

            assert len(rows) == max_rows

            print(f"Maximum Row Limit: {len(rows)}")
            print("Maximum Row Limit: PASS")

            # Test smaller existing limit
            sql = apply_row_limit(
                "SELECT * FROM customers LIMIT 10"
            )

            rows = connection.execute(
                text(sql)
            ).fetchall()

            assert len(rows) == 10

            print("Smaller LIMIT Preservation: PASS")

            # Test excessive limit
            sql = apply_row_limit(
                "SELECT * FROM customers LIMIT 5000"
            )

            rows = connection.execute(
                text(sql)
            ).fetchall()

            assert len(rows) == max_rows

            print("Excessive LIMIT Reduction: PASS")

            # Test aggregate accuracy
            sql = apply_row_limit(
                "SELECT COUNT(*) FROM orders"
            )

            total_orders = connection.execute(
                text(sql)
            ).scalar()

            assert total_orders == 100000

            print(f"Total Orders: {total_orders}")
            print("Aggregate Accuracy: PASS")

            # Verify session timeout
            timeout = connection.execute(
                text("SELECT @@SESSION.MAX_EXECUTION_TIME")
            ).scalar()

            assert timeout == expected_timeout

            print(f"Configured Timeout: {timeout} ms")
            print("Timeout Configuration: PASS")

    finally:

        engine.dispose()


def run_security_tests():

    print("\n" + "=" * 60)
    print("ECOMMERCE AI ANALYST - SECURITY TEST")
    print("=" * 60)

    test_database_permissions()

    test_query_restrictions()

    test_schema_validation()

    test_execution_limits()

    print("\n" + "=" * 60)
    print("ALL SECURITY TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":

    run_security_tests()