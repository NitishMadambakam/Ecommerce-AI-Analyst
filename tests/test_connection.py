from sqlalchemy import text
from database.connection import get_engine


def test_connection():

    engine = get_engine()

    try:

        with engine.connect() as connection:

            version = connection.execute(
                text("SELECT VERSION()")
            ).scalar()

            database = connection.execute(
                text("SELECT DATABASE()")
            ).scalar()

            tables = connection.execute(
                text("SHOW TABLES")
            ).fetchall()

            print("\n===== DATABASE CONNECTION =====")

            print("Connection: Successful")
            print("MySQL Version:", version)
            print("Database:", database)
            print("Total Tables:", len(tables))

            print("\nAvailable Tables:")

            for table in tables:
                print("-", table[0])

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_connection()