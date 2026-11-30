from sqlalchemy.exc import (
    DBAPIError,
    OperationalError,
    TimeoutError as SQLAlchemyTimeoutError
)

from core.exceptions import (
    DatabaseConnectionError,
    QueryExecutionError,
    QueryTimeoutError
)


class DatabaseErrorHandler:

    CONNECTION_ERROR_CODES = {
        1044,
        1045,
        1049,
        2002,
        2003,
        2006,
        2013,
        2055
    }

    QUERY_TIMEOUT_CODES = {
        3024
    }

    # ==========================================
    # EXTRACT MYSQL ERROR CODE
    # ==========================================

    def get_error_code(self, error):

        original_error = getattr(
            error,
            "orig",
            error
        )

        arguments = getattr(
            original_error,
            "args",
            ()
        )

        if arguments and isinstance(
            arguments[0], int
        ):

            return arguments[0]

        return None

    # ==========================================
    # CLASSIFY DATABASE ERROR
    # ==========================================

    def classify(self, error):

        error_code = self.get_error_code(error)

        # SQLAlchemy connection pool timeout

        if isinstance(
            error,
            SQLAlchemyTimeoutError
        ):

            return DatabaseConnectionError(
                "Database connection timed out."
            )

        # MySQL query timeout

        if error_code in self.QUERY_TIMEOUT_CODES:

            return QueryTimeoutError(
                "Query exceeded the configured "
                "execution timeout."
            )

        # Connection and authentication errors

        if error_code in self.CONNECTION_ERROR_CODES:

            return DatabaseConnectionError(
                "Unable to establish or maintain "
                "a database connection."
            )

        # Invalidated database connection

        if isinstance(error, DBAPIError):

            if error.connection_invalidated:

                return DatabaseConnectionError(
                    "Database connection was lost."
                )

        # Unclassified operational error

        if isinstance(error, OperationalError):

            return QueryExecutionError(
                "A database operational error occurred."
            )

        # General execution error

        return QueryExecutionError(
            "Database query execution failed."
        )


# Shared error handler

database_error_handler = DatabaseErrorHandler()