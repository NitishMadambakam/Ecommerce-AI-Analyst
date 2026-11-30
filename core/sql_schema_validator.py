from sqlglot import exp

from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope
from sqlglot.errors import SqlglotError

from core.schema_registry import schema_registry
from core.exceptions import SQLValidationError


class SQLSchemaValidator:

    # ==========================================
    # BUILD SQLGLOT SCHEMA
    # ==========================================

    def build_schema(
        self,
        allowed_tables: list[str]
    ) -> dict:

        schema = {}

        for table_name in allowed_tables:

            if not schema_registry.table_exists(
                table_name
            ):

                raise SQLValidationError(
                    f"Unknown table: {table_name}"
                )

            table_metadata = (
                schema_registry.get_table(table_name)
            )

            schema[table_name] = {

                column["name"]: column["data_type"]

                for column in table_metadata["columns"]

            }

        return schema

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

                    if source.db or source.catalog:

                        raise SQLValidationError(
                            "Database-qualified tables "
                            "are not permitted."
                        )

                    tables.add(source.name)

        return tables

    # ==========================================
    # VALIDATE TABLES
    # ==========================================

    def validate_tables(
        self,
        query: exp.Expression,
        allowed_tables: list[str]
    ) -> set[str]:

        actual_tables = self.extract_tables(query)

        if not actual_tables:

            raise SQLValidationError(
                "Query must reference at least "
                "one physical database table."
            )

        for table_name in actual_tables:

            if not schema_registry.table_exists(
                table_name
            ):

                raise SQLValidationError(
                    f"Unknown table: {table_name}"
                )

            if table_name not in allowed_tables:

                raise SQLValidationError(
                    f"Table outside allowed context: "
                    f"{table_name}"
                )

        return actual_tables

    # ==========================================
    # VALIDATE COLUMNS
    # ==========================================

    def validate_columns(
        self,
        query: exp.Expression,
        schema: dict
    ) -> exp.Expression:

        try:

            qualified_query = qualify(
                expression=query.copy(),
                dialect="mysql",
                schema=schema,
                validate_qualify_columns=True,
                allow_partial_qualification=False,
                quote_identifiers=False,
                identify=False
            )

        except SqlglotError as error:

            raise SQLValidationError(
                f"Column or alias validation failed: "
                f"{error}"
            ) from error

        return qualified_query

    # ==========================================
    # COMPLETE SCHEMA VALIDATION
    # ==========================================

    def validate(
        self,
        query: exp.Expression,
        allowed_tables: list[str]
    ) -> exp.Expression:

        if not isinstance(query, exp.Query):

            raise SQLValidationError(
                "Invalid SQL query expression."
            )

        if not allowed_tables:

            raise SQLValidationError(
                "Allowed tables cannot be empty."
            )

        # 1. Validate physical tables

        self.validate_tables(
            query,
            allowed_tables
        )

        # 2. Build schema from live metadata

        schema = self.build_schema(
            allowed_tables
        )

        # 3. Validate columns and aliases

        self.validate_columns(
            query,
            schema
        )

        # Preserve the original SQL expression.
        # Qualification is used only for validation.

        return query


# Shared validator instance

sql_schema_validator = SQLSchemaValidator()