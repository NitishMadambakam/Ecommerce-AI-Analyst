import sqlglot

from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

from core.agent_schemas import SQLGenerationResult
from core.exceptions import SQLGenerationError


class SQLResponseValidator:

    # ==========================================
    # VALIDATE RESPONSE
    # ==========================================

    def validate(
        self,
        result: SQLGenerationResult,
        allowed_tables: list[str]
    ) -> SQLGenerationResult:

        # 1. Validate response type

        if not isinstance(result, SQLGenerationResult):

            raise SQLGenerationError(
                "Invalid SQL generation response."
            )

        # 2. Validate SQL content

        sql = result.sql.strip()

        if not sql:

            raise SQLGenerationError(
                "Generated SQL cannot be empty."
            )

        if "```" in sql:

            raise SQLGenerationError(
                "SQL must not contain markdown code fences."
            )

        # 3. Validate explanation

        if not result.explanation.strip():

            raise SQLGenerationError(
                "SQL explanation cannot be empty."
            )

        # 4. Parse MySQL query

        try:

            statements = sqlglot.parse(
                sql,
                read="mysql"
            )

        except sqlglot.errors.SqlglotError as error:

            raise SQLGenerationError(
                "Generated SQL could not be parsed."
            ) from error

        # 5. Validate statement count

        if len(statements) != 1:

            raise SQLGenerationError(
                "Exactly one SQL statement is required."
            )

        query = statements[0]

        # 6. Validate query type

        if not isinstance(query, exp.Query):

            raise SQLGenerationError(
                "Only SELECT queries are permitted."
            )

        # 7. Extract physical tables

        actual_tables = self.extract_tables(query)

        # 8. Validate physical table presence

        if not actual_tables:

            raise SQLGenerationError(
                "SQL must reference at least one database table."
            )

        # 9. Validate allowed tables

        unexpected_tables = (
            actual_tables - set(allowed_tables)
        )

        if unexpected_tables:

            raise SQLGenerationError(
                "SQL references unauthorized context tables: "
                + ", ".join(sorted(unexpected_tables))
            )

        # 10. Validate reported tables

        reported_tables = set(result.tables_used)

        if actual_tables != reported_tables:

            raise SQLGenerationError(
                "Reported tables do not match actual SQL tables."
            )

        # 11. Return normalized response

        return result.model_copy(
            update={
                "sql": sql,
                "tables_used": sorted(actual_tables)
            }
        )

    # ==========================================
    # EXTRACT PHYSICAL TABLES
    # ==========================================

    def extract_tables(
        self,
        query: exp.Expression
    ) -> set[str]:

        tables = set()

        for scope in traverse_scope(query):

            for source in scope.sources.values():

                if isinstance(source, exp.Table):

                    # Reject explicitly qualified databases

                    if source.db or source.catalog:

                        raise SQLGenerationError(
                            "Database-qualified table references "
                            "are not permitted."
                        )

                    tables.add(source.name)

        return tables


# Shared validator instance

sql_response_validator = SQLResponseValidator()