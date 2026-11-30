import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL

load_dotenv()


def create_db_engine(username, password):

    if not username or not password:
        raise ValueError("Database credentials are missing.")

    database_url = URL.create(
        drivername="mysql+pymysql",
        username=username,
        password=password,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        database=os.getenv("DB_NAME")
    )

    return create_engine(
        database_url,
        pool_pre_ping=True
    )


def get_engine():
    """
    Administrative connection.
    Used for data generation and maintenance.
    """

    return create_db_engine(
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


def get_readonly_engine():
    """
    Read-only connection with SQL execution timeout.
    """

    engine = create_db_engine(
        username=os.getenv("DB_READONLY_USER"),
        password=os.getenv("DB_READONLY_PASSWORD")
    )

    timeout_ms = int(
        os.getenv("DB_QUERY_TIMEOUT_MS", 10000)
    )

    if timeout_ms <= 0:
        raise ValueError("Query timeout must be positive.")

    @event.listens_for(engine, "connect")
    def configure_connection(dbapi_connection, connection_record):

        cursor = dbapi_connection.cursor()

        try:
            cursor.execute(
                "SET SESSION MAX_EXECUTION_TIME = %s",
                (timeout_ms,)
            )

        finally:
            cursor.close()

    return engine