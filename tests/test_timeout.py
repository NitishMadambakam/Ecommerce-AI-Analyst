import os
import time

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database.connection import get_readonly_engine


def test_query_timeout():

    engine = get_readonly_engine()

    try:

        with engine.connect() as connection:

            print("\n===== QUERY TIMEOUT TEST =====\n")

            expected_timeout = int(
                os.getenv("DB_QUERY_TIMEOUT_MS", 10000)
            )

            timeout = connection.execute(
                text("SELECT @@SESSION.MAX_EXECUTION_TIME")
            ).scalar()

            print(f"Configured Timeout: {timeout} ms")

            assert timeout == expected_timeout

            print("Timeout Configuration: PASS")

            # Test normal query
            start = time.perf_counter()

            total_orders = connection.execute(
                text("SELECT COUNT(*) FROM orders")
            ).scalar()

            elapsed = time.perf_counter() - start

            print(f"\nTotal Orders: {total_orders}")
            print(f"Execution Time: {elapsed:.2f} seconds")
            print("Normal Query Test: PASS")

            # Test timeout
            print("\nTesting long-running query...")

            sleep_seconds = (expected_timeout / 1000) + 5

            start = time.perf_counter()

            try:

                result = connection.execute(
                    text("SELECT SLEEP(:seconds)"),
                    {"seconds": sleep_seconds}
                ).scalar()

                elapsed = time.perf_counter() - start

                print(f"Query Result: {result}")
                print(f"Execution Time: {elapsed:.2f} seconds")

                if result == 1 and elapsed < sleep_seconds:

                    print("Query Timeout Test: PASS")
                    print("Reason: Query interrupted successfully")

                else:

                    raise AssertionError(
                        "Query Timeout Test: FAIL"
                    )

            except DBAPIError as error:

                elapsed = time.perf_counter() - start

                error_code = error.orig.args[0]

                if error_code == 3024:

                    print("Query Timeout Test: PASS")
                    print(f"Execution Time: {elapsed:.2f} seconds")
                    print("Reason: Maximum execution time exceeded")

                else:
                    raise

                connection.rollback()

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_query_timeout()