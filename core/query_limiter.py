import os

import sqlglot
from sqlglot import exp
from dotenv import load_dotenv

load_dotenv()


def apply_row_limit(sql: str, max_rows: int = None) -> str:

    if max_rows is None:

        max_rows = int(
            os.getenv("DB_MAX_ROWS", 1000)
        )

    if max_rows <= 0:
        raise ValueError("Maximum rows must be positive.")

    # Parse SQL using MySQL dialect
    statements = sqlglot.parse(
        sql,
        read="mysql"
    )

    # Allow only one SQL statement
    if len(statements) != 1:
        raise ValueError(
            "Only one SQL statement is allowed."
        )

    query = statements[0]

    # Accept query expressions only
    if not isinstance(query, exp.Query):
        raise ValueError(
            "Only SELECT queries are allowed."
        )

    # Identify existing LIMIT
    existing_limit = query.args.get("limit")

    if existing_limit is None:

        query = query.limit(max_rows)

    else:

        limit_value = existing_limit.expression

        if not isinstance(limit_value, exp.Literal):
            raise ValueError("Invalid LIMIT value.")

        if not limit_value.is_int:
            raise ValueError("LIMIT must be an integer.")

        current_limit = int(limit_value.this)

        if current_limit < 0:
            raise ValueError("LIMIT cannot be negative.")

        if current_limit > max_rows:

            query = query.limit(max_rows)

    return query.sql(dialect="mysql")