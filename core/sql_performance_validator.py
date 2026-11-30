import os

from dotenv import load_dotenv
from sqlglot import exp

from core.query_limiter import apply_row_limit
from core.exceptions import SQLValidationError


load_dotenv()


class SQLPerformanceValidator:

    def __init__(self):

        self.max_joins = int(
            os.getenv("SQL_MAX_JOINS", 8)
        )

        self.max_subqueries = int(
            os.getenv("SQL_MAX_SUBQUERIES", 5)
        )

        self.max_ctes = int(
            os.getenv("SQL_MAX_CTES", 5)
        )

        self.max_offset = int(
            os.getenv("SQL_MAX_OFFSET", 10000)
        )

        self.max_unions = int(
            os.getenv("SQL_MAX_UNIONS", 3)
        )

        self.max_rows = int(
            os.getenv("DB_MAX_ROWS", 1000)
        )

        self.validate_configuration()

    # ==========================================
    # CONFIGURATION VALIDATION
    # ==========================================

    def validate_configuration(self):

        limits = {
            "Maximum JOINs": self.max_joins,
            "Maximum subqueries": self.max_subqueries,
            "Maximum CTEs": self.max_ctes,
            "Maximum OFFSET": self.max_offset,
            "Maximum UNIONs": self.max_unions,
            "Maximum rows": self.max_rows
        }

        for name, value in limits.items():

            if value <= 0:

                raise ValueError(
                    f"{name} must be positive."
                )

    # ==========================================
    # QUERY COMPLEXITY VALIDATION
    # ==========================================

    def validate_complexity(self, query):

        checks = [

            (
                exp.Join,
                self.max_joins,
                "JOINs"
            ),

            (
                exp.Subquery,
                self.max_subqueries,
                "subqueries"
            ),

            (
                exp.CTE,
                self.max_ctes,
                "CTEs"
            ),

            (
                exp.Union,
                self.max_unions,
                "UNION operations"
            )
        ]

        for node_type, maximum, label in checks:

            count = sum(
                1 for _ in query.find_all(node_type)
            )

            if count > maximum:

                raise SQLValidationError(
                    f"Query contains {count} {label}. "
                    f"Maximum allowed: {maximum}."
                )

    # ==========================================
    # RECURSIVE CTE VALIDATION
    # ==========================================

    def validate_recursive_ctes(self, query):

        for with_clause in query.find_all(exp.With):

            if with_clause.args.get("recursive"):

                raise SQLValidationError(
                    "Recursive CTEs are not permitted."
                )

    # ==========================================
    # OFFSET VALIDATION
    # ==========================================

    def validate_offsets(self, query):

        for offset in query.find_all(exp.Offset):

            value = offset.expression

            if not isinstance(value, exp.Literal):

                raise SQLValidationError(
                    "OFFSET must be an integer literal."
                )

            if not value.is_int:

                raise SQLValidationError(
                    "OFFSET must be an integer."
                )

            offset_value = int(value.this)

            if offset_value < 0:

                raise SQLValidationError(
                    "OFFSET cannot be negative."
                )

            if offset_value > self.max_offset:

                raise SQLValidationError(
                    f"OFFSET exceeds maximum allowed "
                    f"value of {self.max_offset}."
                )

    # ==========================================
    # COMPLETE PERFORMANCE VALIDATION
    # ==========================================

    def validate(
        self,
        query: exp.Expression
    ) -> str:

        if not isinstance(query, exp.Query):

            raise SQLValidationError(
                "Invalid SQL query expression."
            )

        # 1. Check query complexity

        self.validate_complexity(query)

        # 2. Block recursive CTEs

        self.validate_recursive_ctes(query)

        # 3. Validate OFFSET values

        self.validate_offsets(query)

        # 4. Convert AST into MySQL SQL

        sql = query.sql(dialect="mysql")

        # 5. Apply maximum row limit

        try:

            limited_sql = apply_row_limit(
                sql,
                max_rows=self.max_rows
            )

        except ValueError as error:

            raise SQLValidationError(
                str(error)
            ) from error

        return limited_sql


# Shared validator instance

sql_performance_validator = SQLPerformanceValidator()