import sqlglot

from sqlglot import exp

from core.exceptions import SQLValidationError


class SQLSecurityValidator:

    BLOCKED_NODE_TYPES = {
        "Insert",
        "Update",
        "Delete",
        "Drop",
        "Create",
        "Alter",
        "TruncateTable",
        "Merge",
        "Command",
        "Grant",
        "Revoke",
        "Transaction",
        "Commit",
        "Rollback",
        "Set",
        "Use",
        "Into",
        "Lock",
        "Hint",
        "Parameter",
        "SessionParameter",
        "PropertyEQ",
        "Execute",
        "Copy"
    }

    BLOCKED_FUNCTIONS = {
        "SLEEP",
        "BENCHMARK",
        "LOAD_FILE",
        "GET_LOCK",
        "RELEASE_LOCK",
        "RELEASE_ALL_LOCKS",
        "IS_FREE_LOCK",
        "IS_USED_LOCK",
        "MASTER_POS_WAIT",
        "SOURCE_POS_WAIT",
        "WAIT_FOR_EXECUTED_GTID_SET",
        "WAIT_UNTIL_SQL_THREAD_AFTER_GTIDS",
        "DATABASE",
        "SCHEMA",
        "USER",
        "CURRENT_USER",
        "SESSION_USER",
        "SYSTEM_USER",
        "VERSION",
        "CONNECTION_ID",
        "LAST_INSERT_ID"
    }
    ALLOWED_FUNCTIONS = {
        # Aggregation
        "COUNT",
        "SUM",
        "AVG",
        "MIN",
        "MAX",
        "GROUP_CONCAT",
        "STDDEV",
        "STDDEV_POP",
        "STDDEV_SAMP",
        "VARIANCE",
        "VAR_POP",
        "VAR_SAMP",

        # Numeric
        "ROUND",
        "ABS",
        "CEIL",
        "CEILING",
        "FLOOR",
        "POWER",
        "POW",
        "SQRT",
        "MOD",

        # Conditional
        "COALESCE",
        "NULLIF",
        "IFNULL",
        "IF",
        "CASE",

        # Logical operators
        "AND",
        "OR",
        "NOT",

        # Date and time
        "DATE",
        "YEAR",
        "MONTH",
        "DAY",
        "DAY_OF_MONTH",
        "DAYOFMONTH",
        "QUARTER",
        "WEEK",
        "MONTHNAME",
        "DAYNAME",
        "DATE_FORMAT",
        "TIME_TO_STR",
        "STR_TO_DATE",
        "STR_TO_TIME",
        "DATEDIFF",
        "DATE_DIFF",
        "TIMESTAMPDIFF",
        "TIMESTAMP_DIFF",
        "DATE_ADD",
        "DATE_SUB",
        "LAST_DAY",
        "EXTRACT",
        "CURRENT_DATE",
        "CURRENT_TIMESTAMP",
        "TS_OR_DS_TO_TIMESTAMP",

        # String
        "CONCAT",
        "CONCAT_WS",
        "UPPER",
        "LOWER",
        "LENGTH",
        "CHAR_LENGTH",
        "SUBSTRING",
        "LEFT",
        "RIGHT",
        "TRIM",
        "LTRIM",
        "RTRIM",
        "REPLACE",

        # Conversion
        "CAST",
        "CONVERT",

        # Comparison
        "GREATEST",
        "LEAST",

        # Window functions
        "ROW_NUMBER",
        "RANK",
        "DENSE_RANK",
        "LAG",
        "LEAD",
        "FIRST_VALUE",
        "LAST_VALUE"
    }

    BLOCKED_DATABASES = {
        "mysql",
        "information_schema",
        "performance_schema",
        "sys"
    }

    # ==========================================
    # VALIDATE SQL
    # ==========================================

    def validate(self, sql: str) -> exp.Expression:

        # 1. Validate input

        if not isinstance(sql, str):

            raise SQLValidationError(
                "SQL must be a string."
            )

        sql = sql.strip()

        if not sql:

            raise SQLValidationError(
                "SQL cannot be empty."
            )

        # 2. Reject markdown formatting

        if "```" in sql:

            raise SQLValidationError(
                "Markdown code fences are not permitted."
            )

        # 3. Reject excessive query length

        if len(sql) > 20000:

            raise SQLValidationError(
                "SQL exceeds the maximum permitted length."
            )

        # 4. Reject comments and optimizer hints
        # Conservative policy: these markers are rejected
        # even when they occur inside string literals.

        for marker in ["--", "/*", "*/", "#"]:

            if marker in sql:

                raise SQLValidationError(
                    "SQL comments and hints are not permitted."
                )

        # 5. Parse SQL

        try:

            statements = sqlglot.parse(
                sql,
                read="mysql"
            )

        except sqlglot.errors.SqlglotError as error:

            raise SQLValidationError(
                "Invalid SQL syntax."
            ) from error

        # 6. Enforce single statement

        if len(statements) != 1:

            raise SQLValidationError(
                "Exactly one SQL statement is permitted."
            )

        query = statements[0]

        # 7. Allow only SELECT-based queries

        if not isinstance(
            query,
            (exp.Select, exp.Union)
        ):

            raise SQLValidationError(
                "Only SELECT-based queries are permitted."
            )

        # 8. Validate all AST nodes

        self.validate_nodes(query)

        # 9. Validate functions

        self.validate_functions(query)

        # 10. Validate database references

        self.validate_databases(query)

        return query

    # ==========================================
    # VALIDATE AST NODES
    # ==========================================

    def validate_nodes(self, query):

        for node in query.walk():

            node_type = type(node).__name__

            if node_type in self.BLOCKED_NODE_TYPES:

                raise SQLValidationError(
                    f"Prohibited SQL operation: {node_type}"
                )

            if node.comments:

                raise SQLValidationError(
                    "SQL comments are not permitted."
                )

    # ==========================================
    # VALIDATE SQL FUNCTIONS
    # ==========================================

    def validate_functions(self, query):

        for function in query.find_all(exp.Func):

            if isinstance(function, exp.Anonymous):

                function_name = function.name.upper()

            else:

                function_name = function.sql_name().upper()

            if function_name in self.BLOCKED_FUNCTIONS:

                raise SQLValidationError(
                    f"Prohibited SQL function: "
                    f"{function_name}"
                )

            if function_name not in self.ALLOWED_FUNCTIONS:

                raise SQLValidationError(
                    f"Unapproved SQL function: "
                    f"{function_name}"
                )
    # ==========================================
    # VALIDATE DATABASE REFERENCES
    # ==========================================

    def validate_databases(self, query):

        for table in query.find_all(exp.Table):

            database = table.db.lower()

            if database in self.BLOCKED_DATABASES:

                raise SQLValidationError(
                    "System database access is prohibited."
                )

            if table.db or table.catalog:

                raise SQLValidationError(
                    "Database-qualified table references "
                    "are not permitted."
                )


# Shared validator instance

sql_security_validator = SQLSecurityValidator()