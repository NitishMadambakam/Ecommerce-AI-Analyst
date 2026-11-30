from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database.connection import get_readonly_engine


def test_readonly_connection():

    engine = get_readonly_engine()

    try:

        with engine.connect() as connection:

            print("\n===== READ-ONLY CONNECTION TEST =====\n")

            user = connection.execute(
                text("SELECT CURRENT_USER()")
            ).scalar()

            database = connection.execute(
                text("SELECT DATABASE()")
            ).scalar()

            total_orders = connection.execute(
                text("SELECT COUNT(*) FROM orders")
            ).scalar()

            print(f"Connected User: {user}")
            print(f"Database: {database}")
            print(f"Total Orders: {total_orders}")

            print("Read Test: PASS")

            try:

                connection.execute(
                    text("""
                        UPDATE customers
                        SET first_name = first_name
                        WHERE 1 = 0
                    """)
                )

                connection.rollback()

                raise AssertionError(
                    "Write Protection Test: FAIL"
                )

            except DBAPIError as error:

                connection.rollback()

                error_code = error.orig.args[0]

                if error_code == 1142:

                    print("Write Protection Test: PASS")
                    print("Reason: UPDATE permission denied")

                else:
                    raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_readonly_connection()