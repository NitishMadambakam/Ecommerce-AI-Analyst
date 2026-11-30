import pytest

from sqlalchemy.exc import (
    OperationalError,
    ProgrammingError,
    TimeoutError as SQLAlchemyTimeoutError
)

from core.database_error_handler import (
    database_error_handler
)

from core.exceptions import (
    DatabaseConnectionError,
    QueryExecutionError,
    QueryTimeoutError
)


# ==========================================
# HELPER
# ==========================================

def create_database_error(
    code,
    error_class=OperationalError
):

    return error_class(
        statement="SELECT COUNT(*) FROM orders",
        params=None,
        orig=Exception(code, "Simulated error")
    )


# ==========================================
# ERROR CODE EXTRACTION
# ==========================================

def test_extract_error_code():

    error = create_database_error(3024)

    assert (
        database_error_handler.get_error_code(error)
        == 3024
    )


def test_missing_error_code():

    error = Exception("Unknown error")

    assert (
        database_error_handler.get_error_code(error)
        is None
    )


# ==========================================
# QUERY TIMEOUT
# ==========================================

def test_query_timeout():

    error = create_database_error(3024)

    result = database_error_handler.classify(error)

    assert isinstance(result, QueryTimeoutError)


# ==========================================
# CONNECTION ERRORS
# ==========================================

@pytest.mark.parametrize(
    "error_code",
    [
        1044,
        1045,
        1049,
        2002,
        2003,
        2006,
        2013,
        2055
    ]
)
def test_connection_errors(error_code):

    error = create_database_error(error_code)

    result = database_error_handler.classify(error)

    assert isinstance(
        result,
        DatabaseConnectionError
    )


# ==========================================
# CONNECTION POOL TIMEOUT
# ==========================================

def test_connection_pool_timeout():

    error = SQLAlchemyTimeoutError(
        "Connection pool timeout."
    )

    result = database_error_handler.classify(error)

    assert isinstance(
        result,
        DatabaseConnectionError
    )


# ==========================================
# INVALIDATED CONNECTION
# ==========================================

def test_invalidated_connection():

    error = OperationalError(
        statement="SELECT COUNT(*) FROM orders",
        params=None,
        orig=Exception("Connection lost"),
        connection_invalidated=True
    )

    result = database_error_handler.classify(error)

    assert isinstance(
        result,
        DatabaseConnectionError
    )


# ==========================================
# QUERY EXECUTION ERRORS
# ==========================================

@pytest.mark.parametrize(
    "error_code",
    [
        1054,
        1064,
        1146
    ]
)
def test_query_execution_errors(error_code):

    error = create_database_error(
        error_code,
        ProgrammingError
    )

    result = database_error_handler.classify(error)

    assert isinstance(
        result,
        QueryExecutionError
    )


# ==========================================
# UNKNOWN DATABASE ERROR
# ==========================================

def test_unknown_database_error():

    error = Exception("Unexpected failure")

    result = database_error_handler.classify(error)

    assert isinstance(
        result,
        QueryExecutionError
    )


# ==========================================
# SENSITIVE ERROR INFORMATION
# ==========================================

def test_sensitive_information_not_exposed():

    error = OperationalError(
        statement="SELECT COUNT(*) FROM orders",
        params=None,
        orig=Exception(
            1045,
            "Sensitive database credentials"
        )
    )

    result = database_error_handler.classify(error)

    assert "Sensitive database credentials" not in (
        str(result)
    )