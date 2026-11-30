import pytest

from core.sql_correction_policy import (
    SQLCorrectionPolicy
)


@pytest.fixture
def policy():

    return SQLCorrectionPolicy()


# ==========================================
# CORRECTABLE VALIDATION ERRORS
# ==========================================

@pytest.mark.parametrize(
    "error",
    [
        "Unknown column: total_sales",
        "Unknown SQL column.",
        "Unknown table: sales",
        "Unknown SQL table.",
        "Invalid column reference.",
        "Invalid SQL column.",
        "Invalid table reference.",
        "Invalid SQL table.",
        "Column not found.",
        "Table not found.",
        "Ambiguous column reference.",
        "Could not resolve column.",
        "Schema validation failed.",
        "Join validation failed.",
        "Invalid join condition.",
        "Foreign key relationship missing.",
        "SQL syntax error.",
        "SQL parse error.",
        "Too many joins.",
        "Too many subqueries.",
        "Too many CTEs.",
        "Query complexity exceeded.",
        "Offset exceeds maximum."
    ]
)
def test_correctable_errors(policy, error):

    assert policy.can_retry(
        validation_errors=[error],
        retry_count=0,
        max_retries=2
    ) is True


# ==========================================
# NON-CORRECTABLE VALIDATION ERRORS
# ==========================================

@pytest.mark.parametrize(
    "error",
    [
        "Security validation failed.",
        "Blocked SQL function: SLEEP.",
        "Forbidden SQL statement.",
        "Prohibited operation.",
        "Unsafe SQL detected.",
        "DELETE is not permitted.",
        "UPDATE is not allowed.",
        "Read-only queries required.",
        "Multiple SQL statements detected.",
        "Database connection failed.",
        "Connection refused.",
        "Connection lost.",
        "Access denied.",
        "Authentication failed.",
        "Permission denied.",
        "Query timeout.",
        "Unexpected validation failure.",
        "Internal error."
    ]
)
def test_non_correctable_errors(policy, error):

    assert policy.can_retry(
        validation_errors=[error],
        retry_count=0,
        max_retries=2
    ) is False


# ==========================================
# RETRY LIMIT TESTS
# ==========================================

@pytest.mark.parametrize(
    "retry_count,max_retries,expected",
    [
        (0, 2, True),
        (1, 2, True),
        (2, 2, False),
        (3, 2, False),
        (0, 0, False),
        (0, 1, True),
        (1, 1, False),
        (2, 3, True),
        (3, 3, False)
    ]
)
def test_retry_limits(
    policy,
    retry_count,
    max_retries,
    expected
):

    assert policy.can_retry(
        validation_errors=["Unknown column."],
        retry_count=retry_count,
        max_retries=max_retries
    ) is expected


# ==========================================
# INVALID RETRY CONFIGURATION
# ==========================================

@pytest.mark.parametrize(
    "retry_count,max_retries",
    [
        (-1, 2),
        (0, -1),
        (0, 4),
        ("0", 2),
        (0, "2"),
        (True, 2),
        (0, False),
        (None, 2),
        (0, None)
    ]
)
def test_invalid_retry_configuration(
    policy,
    retry_count,
    max_retries
):

    assert policy.can_retry(
        validation_errors=["Unknown column."],
        retry_count=retry_count,
        max_retries=max_retries
    ) is False


# ==========================================
# MULTIPLE VALIDATION ERRORS
# ==========================================

def test_multiple_correctable_errors(policy):

    assert policy.can_retry(
        validation_errors=[
            "Unknown column.",
            "Invalid join condition."
        ],
        retry_count=0,
        max_retries=2
    ) is True


def test_mixed_security_and_correctable_errors(policy):

    assert policy.can_retry(
        validation_errors=[
            "Unknown column.",
            "Security validation failed."
        ],
        retry_count=0,
        max_retries=2
    ) is False


def test_security_error_priority(policy):

    assert policy.can_retry(
        validation_errors=[
            "Schema validation failed.",
            "Blocked SQL function."
        ],
        retry_count=0,
        max_retries=2
    ) is False


def test_mixed_unknown_and_correctable_errors(policy):

    assert policy.can_retry(
        validation_errors=[
            "Unknown column.",
            "Unrecognized failure."
        ],
        retry_count=0,
        max_retries=2
    ) is False


# ==========================================
# INVALID ERROR INPUT
# ==========================================

@pytest.mark.parametrize(
    "errors",
    [
        [],
        None,
        "",
        "Unknown column.",
        [None],
        [100],
        [""],
        ["   "]
    ]
)
def test_invalid_error_input(policy, errors):

    assert policy.can_retry(
        validation_errors=errors,
        retry_count=0,
        max_retries=2
    ) is False


# ==========================================
# UNKNOWN ERRORS
# ==========================================

def test_unknown_error(policy):

    assert policy.can_retry(
        validation_errors=[
            "Something went wrong."
        ],
        retry_count=0,
        max_retries=2
    ) is False


# ==========================================
# CASE INSENSITIVITY
# ==========================================

def test_case_insensitivity(policy):

    assert policy.can_retry(
        validation_errors=[
            "UNKNOWN COLUMN: revenue"
        ],
        retry_count=0,
        max_retries=2
    ) is True


def test_security_case_insensitivity(policy):

    assert policy.can_retry(
        validation_errors=[
            "SECURITY VALIDATION FAILED"
        ],
        retry_count=0,
        max_retries=2
    ) is False


# ==========================================
# WHITESPACE NORMALIZATION
# ==========================================

def test_whitespace_normalization(policy):

    assert policy.can_retry(
        validation_errors=[
            "   Unknown column.   "
        ],
        retry_count=0,
        max_retries=2
    ) is True