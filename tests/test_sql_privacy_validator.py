import pytest

from core.privacy_policy import privacy_policy

from core.sql_privacy_validator import (
    sql_privacy_validator
)


# ==========================================
# 1. RESTRICTED COLUMN POLICY
# ==========================================

@pytest.mark.parametrize(
    "column",
    [
        "email",
        "EMAIL",
        "first_name",
        "last_name",
        "First Name",
        "phone_number",
        "password",
        "card_number"
    ]
)
def test_restricted_columns(column):

    assert privacy_policy.is_restricted_column(
        column
    ) is True


# ==========================================
# 2. ALLOWED COLUMN POLICY
# ==========================================

@pytest.mark.parametrize(
    "column",
    [
        "customer_id",
        "order_id",
        "city",
        "state",
        "country",
        "product_name",
        "registration_date",
        "quantity",
        "unit_price"
    ]
)
def test_allowed_columns(column):

    assert privacy_policy.is_restricted_column(
        column
    ) is False


# ==========================================
# 3. ALLOWED SQL QUERIES
# ==========================================

@pytest.mark.parametrize(
    "sql",
    [
        "SELECT COUNT(*) FROM customers",

        "SELECT city FROM customers",

        """
        SELECT COUNT(DISTINCT customer_id)
        FROM customers
        """,

        """
        SELECT state, COUNT(*) AS total_customers
        FROM customers
        GROUP BY state
        """,

        """
        SELECT SUM(quantity * unit_price)
        FROM order_items
        """,

        """
        SELECT COUNT(*) FROM orders
        WHERE order_status = 'Delivered'
        """,

        """
        SELECT COUNT(DISTINCT c.customer_id)
        FROM customers c
        JOIN orders o
        ON c.customer_id = o.customer_id
        """
    ]
)
def test_allowed_sql(sql):

    errors = sql_privacy_validator.validate(sql)

    assert errors == []


# ==========================================
# 4. RESTRICTED SQL QUERIES
# ==========================================

@pytest.mark.parametrize(
    "sql",
    [
        "SELECT email FROM customers",

        "SELECT EMAIL FROM customers",

        "SELECT first_name FROM customers",

        "SELECT last_name FROM customers",

        "SELECT email AS contact FROM customers",

        "SELECT c.email FROM customers c",

        """
        SELECT CONCAT(first_name, last_name)
        FROM customers
        """,

        """
        SELECT LOWER(email)
        FROM customers
        """,

        """
        SELECT COUNT(email)
        FROM customers
        """,

        """
        SELECT city FROM customers
        WHERE email = 'test@example.com'
        """,

        """
        SELECT city FROM customers
        ORDER BY email
        """,

        """
        SELECT email, COUNT(*)
        FROM customers
        GROUP BY email
        """,

        """
        SELECT customer_id
        FROM customers
        WHERE customer_id IN (
            SELECT customer_id
            FROM customers
            WHERE email IS NOT NULL
        )
        """,

        """
        WITH contacts AS (
            SELECT email FROM customers
        )
        SELECT email FROM contacts
        """
    ]
)
def test_restricted_sql(sql):

    errors = sql_privacy_validator.validate(sql)

    assert len(errors) > 0

    assert any(
        "Privacy:" in error
        for error in errors
    )


# ==========================================
# 5. WILDCARD PROTECTION
# ==========================================

@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM customers",

        "SELECT c.* FROM customers c",

        "SELECT * FROM orders",

        """
        SELECT *
        FROM (
            SELECT customer_id FROM customers
        ) AS customer_data
        """
    ]
)
def test_wildcard_protection(sql):

    errors = sql_privacy_validator.validate(sql)

    assert any(
        "Wildcard" in error
        for error in errors
    )


# ==========================================
# 6. INVALID SQL PROTECTION
# ==========================================

@pytest.mark.parametrize(
    "sql",
    [
        "",
        "   ",
        None,
        "SELECT (",
        "SELECT 1; SELECT 2;"
    ]
)
def test_invalid_sql(sql):

    errors = sql_privacy_validator.validate(sql)

    assert len(errors) > 0


# ==========================================
# 7. DUPLICATE ERROR PROTECTION
# ==========================================

def test_duplicate_error_protection():

    sql = """
    SELECT email, LOWER(email)
    FROM customers
    ORDER BY email
    """

    errors = sql_privacy_validator.validate(sql)

    assert len(errors) == 1


# ==========================================
# 8. MULTIPLE RESTRICTED COLUMNS
# ==========================================

def test_multiple_restricted_columns():

    sql = """
    SELECT first_name, last_name, email
    FROM customers
    """

    errors = sql_privacy_validator.validate(sql)

    assert len(errors) == 3