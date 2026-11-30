import os
import logging

from time import perf_counter

from dotenv import load_dotenv

from database.connection import get_readonly_engine

from sqlalchemy.exc import SQLAlchemyError

from core.database_error_handler import (
    database_error_handler
)

from core.sql_security_validator import (
    sql_security_validator
)

from core.sql_performance_validator import (
    sql_performance_validator
)

from core.exceptions import SQLValidationError

from core.sql_privacy_validator import (
    sql_privacy_validator
)


load_dotenv()

logger = logging.getLogger(__name__)


class QueryExecutor:

    def __init__(self):

        self.max_rows = int(
            os.getenv("DB_MAX_ROWS", 1000)
        )

        if self.max_rows <= 0:

            raise ValueError(
                "Maximum rows must be positive."
            )

    # ==========================================
    # PREPARE SQL
    # ==========================================

    def prepare_sql(self, sql: str) -> str:

        # Recheck SQL security

        query = sql_security_validator.validate(
            sql
        )

        # Enforce performance restrictions
        # and maximum row limit

        prepared_sql = (
            sql_performance_validator.validate(
                query
            )
        )

        privacy_errors = sql_privacy_validator.validate(sql)

        if privacy_errors:

            raise SQLValidationError(
                "Query violates the data privacy policy."
            )

        # Revalidate rewritten SQL

        sql_security_validator.validate(
            prepared_sql
        )

        return prepared_sql

    # ==========================================
    # EXECUTE QUERY
    # ==========================================

    def execute(self, sql: str) -> dict:

        prepared_sql = self.prepare_sql(sql)

        engine = None

        start_time = perf_counter()

        try:

            engine = get_readonly_engine()

            with engine.connect() as connection:

                result = connection.exec_driver_sql(
                    prepared_sql,
                    execution_options={"no_parameters": True}
                )

                try:

                    if not result.returns_rows:

                        raise SQLValidationError(
                            "Query must return rows."
                        )

                    columns = list(result.keys())

                    if len(columns) != len(set(columns)):

                        raise SQLValidationError(
                            "Duplicate result column names. "
                            "Use unique column aliases."
                        )

                    records = result.mappings().fetchmany(
                        self.max_rows + 1
                    )

                    if len(records) > self.max_rows:

                        raise SQLValidationError(
                            "Query exceeded maximum row limit."
                        )

                    rows = [
                        dict(record)
                        for record in records
                    ]

                finally:

                    result.close()

            elapsed = perf_counter() - start_time

            logger.info(
                "Query executed | Rows: %s "
                "| Columns: %s | Latency: %.3f seconds",
                len(rows),
                len(columns),
                elapsed
            )

            return {
                "columns": columns,
                "rows": rows,
                "row_count": len(rows),
                "execution_time_seconds": round(
                    elapsed, 4
                )
            }

        except SQLAlchemyError as error:
            classified_error = (
                database_error_handler.classify(error)
            )

            logger.error(
                "Database execution failed | "
                "Error: %s | MySQL Code: %s",
                classified_error.error_code,
                database_error_handler.get_error_code(
                    error
                )
            )

            raise classified_error from error

        finally:

            if engine is not None:

                engine.dispose()


# Shared executor instance

query_executor = QueryExecutor()