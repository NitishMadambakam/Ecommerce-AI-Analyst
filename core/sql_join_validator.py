from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

from core.schema_registry import schema_registry
from core.exceptions import SQLValidationError


class SQLJoinValidator:

    # ==========================================
    # LOAD DATABASE RELATIONSHIPS
    # ==========================================

    def get_relationships(self) -> set:

        relationships = set()

        for table_name in schema_registry.get_tables():

            metadata = schema_registry.get_table(
                table_name
            )

            for fk in metadata["foreign_keys"]:

                target_table = fk["referenced_table"]

                for source_column, target_column in zip(
                    fk["columns"],
                    fk["referenced_columns"]
                ):

                    relationships.add(
                        (
                            table_name,
                            source_column,
                            target_table,
                            target_column
                        )
                    )

                    # Allow reverse JOIN direction

                    relationships.add(
                        (
                            target_table,
                            target_column,
                            table_name,
                            source_column
                        )
                    )

        return relationships

    # ==========================================
    # VALIDATE JOIN CONDITION
    # ==========================================

    def validate_join_condition(
        self,
        condition,
        joined_alias,
        previous_aliases,
        sources,
        relationships
    ):

        # Split only mandatory AND conditions.
        # Do not treat an equality inside OR
        # as a guaranteed JOIN relationship.

        conditions = self.split_conditions(
            condition
        )

        for expression in conditions:

            if not isinstance(expression, exp.EQ):

                continue

            left = expression.this
            right = expression.expression

            if not isinstance(left, exp.Column):

                continue

            if not isinstance(right, exp.Column):

                continue

            left_alias = left.table
            right_alias = right.table

            # The JOIN must connect the new table
            # to a previously available table.

            connects_tables = (

                left_alias == joined_alias
                and right_alias in previous_aliases

            ) or (

                right_alias == joined_alias
                and left_alias in previous_aliases

            )

            if not connects_tables:

                continue

            left_source = sources.get(left_alias)
            right_source = sources.get(right_alias)

            if left_source is None:

                continue

            if right_source is None:

                continue

            # Physical table relationships

            if (
                isinstance(left_source, exp.Table)
                and isinstance(right_source, exp.Table)
            ):

                relationship = (
                    left_source.name,
                    left.name,
                    right_source.name,
                    right.name
                )

                if relationship in relationships:

                    return

            else:

                # Derived tables and CTEs require
                # additional column-lineage validation.
                # Do not silently approve them.

                continue

        raise SQLValidationError(
            f"No approved JOIN relationship found "
            f"for alias '{joined_alias}'."
        )

    # ==========================================
    # SPLIT AND CONDITIONS
    # ==========================================

    def split_conditions(self, condition):

        if isinstance(condition, exp.Paren):

            return self.split_conditions(
                condition.this
            )

        if isinstance(condition, exp.And):

            return (
                self.split_conditions(condition.this)
                + self.split_conditions(
                    condition.expression
                )
            )

        return [condition]

    # ==========================================
    # VALIDATE ALL JOINS
    # ==========================================

    def validate(
        self,
        query: exp.Expression
    ) -> exp.Expression:

        if not isinstance(query, exp.Query):

            raise SQLValidationError(
                "Invalid SQL query expression."
            )

        relationships = self.get_relationships()

        for scope in traverse_scope(query):

            if not isinstance(
                scope.expression,
                exp.Select
            ):

                continue

            joins = scope.expression.args.get(
                "joins", []
            )

            if not joins:

                continue

            sources = scope.sources

            from_clause = scope.expression.args.get(
                "from_"
            )

            if from_clause is None:

                raise SQLValidationError(
                    "JOIN requires a FROM clause."
                )

            previous_aliases = {
                from_clause.this.alias_or_name
            }

            for join in joins:

                joined_alias = join.this.alias_or_name

                join_kind = str(
                    join.args.get("kind") or ""
                ).upper()

                join_method = str(
                    join.args.get("method") or ""
                ).upper()

                # Reject Cartesian JOINs

                if join_kind == "CROSS":

                    raise SQLValidationError(
                        "CROSS JOIN is not permitted."
                    )

                if join_method == "NATURAL":

                    raise SQLValidationError(
                        "NATURAL JOIN is not permitted."
                    )

                if join.args.get("using"):

                    raise SQLValidationError(
                        "JOIN USING is not permitted. "
                        "Use an explicit ON condition."
                    )

                condition = join.args.get("on")

                if condition is None:

                    raise SQLValidationError(
                        "JOIN must contain an "
                        "explicit ON condition."
                    )

                self.validate_join_condition(
                    condition=condition,
                    joined_alias=joined_alias,
                    previous_aliases=previous_aliases,
                    sources=sources,
                    relationships=relationships
                )

                previous_aliases.add(joined_alias)

        return query


# Shared validator instance

sql_join_validator = SQLJoinValidator()