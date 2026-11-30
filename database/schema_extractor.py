from sqlalchemy import inspect

from database.connection import get_readonly_engine


def extract_schema():
    """
    Dynamically extract database tables, columns,
    primary keys, foreign keys and unique constraints.
    """

    engine = get_readonly_engine()

    try:

        inspector = inspect(engine)

        table_names = inspector.get_table_names()

        schema = {}

        for table_name in sorted(table_names):

            # ==========================================
            # COLUMN METADATA
            # ==========================================

            columns = inspector.get_columns(table_name)

            column_metadata = []

            for column in columns:

                column_type = column["type"]

                column_metadata.append({
                    "name": column["name"],
                    "data_type": str(column_type),
                    "nullable": column["nullable"],
                    "default": column.get("default"),
                    "autoincrement": column.get(
                        "autoincrement", False
                    ),
                    "enum_values": getattr(
                        column_type, "enums", None
                    )
                })

            # ==========================================
            # PRIMARY KEYS
            # ==========================================

            primary_key = inspector.get_pk_constraint(
                table_name
            )

            primary_keys = primary_key.get(
                "constrained_columns", []
            )

            # ==========================================
            # FOREIGN KEYS
            # ==========================================

            foreign_keys = []

            for fk in inspector.get_foreign_keys(
                table_name
            ):

                foreign_keys.append({
                    "constraint_name": fk.get("name"),
                    "columns": fk["constrained_columns"],
                    "referenced_table": fk["referred_table"],
                    "referenced_columns": fk["referred_columns"]
                })

            # ==========================================
            # UNIQUE CONSTRAINTS
            # ==========================================

            unique_constraints = []

            for constraint in inspector.get_unique_constraints(
                table_name
            ):

                unique_constraints.append({
                    "constraint_name": constraint.get("name"),
                    "columns": constraint["column_names"]
                })

            # ==========================================
            # COMPLETE TABLE METADATA
            # ==========================================

            schema[table_name] = {
                "table_name": table_name,
                "column_count": len(column_metadata),
                "columns": column_metadata,
                "primary_keys": primary_keys,
                "foreign_keys": foreign_keys,
                "unique_constraints": unique_constraints
            }

        return schema

    finally:

        engine.dispose()