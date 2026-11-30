import json

from datetime import datetime, date
from zoneinfo import ZoneInfo

from core.schema_registry import schema_registry
from core.business_registry import business_registry


class ContextBuilder:

    # ==========================================
    # BUILD TABLE CATALOG
    # ==========================================

    def build_table_catalog(self) -> str:

        schema = schema_registry.load_schema()

        lines = []

        for table_name, metadata in schema.items():

            columns = [
                column["name"]
                for column in metadata["columns"]
            ]

            lines.append(
                f"Table: {table_name}"
            )

            lines.append(
                f"Columns: {', '.join(columns)}"
            )

            for fk in metadata["foreign_keys"]:

                source_columns = ", ".join(
                    fk["columns"]
                )

                target_columns = ", ".join(
                    fk["referenced_columns"]
                )

                lines.append(
                    f"Relationship: "
                    f"{table_name}({source_columns}) "
                    f"-> "
                    f"{fk['referenced_table']}"
                    f"({target_columns})"
                )

            lines.append("")

        return "\n".join(lines).strip()

    # ==========================================
    # BUILD METRIC CATALOG
    # ==========================================

    def build_metric_catalog(self) -> str:

        metrics = business_registry.get_metric_catalog()

        lines = []

        for metric in metrics:

            lines.append(
                f"Metric Key: {metric['key']}"
            )

            lines.append(
                f"Name: {metric['name']}"
            )

            lines.append(
                f"Description: {metric['description']}"
            )

            lines.append(
                f"Synonyms: "
                f"{', '.join(metric['synonyms'])}"
            )

            lines.append("")

        return "\n".join(lines).strip()

    # ==========================================
    # BUILD DATE CONTEXT
    # ==========================================

    def build_date_context(
        self,
        reference_date: date | None = None
    ) -> str:

        if reference_date is None:

            reference_date = datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).date()

        return (
            f"Current Date: {reference_date.isoformat()}\n"
            "Timezone: Asia/Kolkata\n"
            "Date Format: YYYY-MM-DD\n"
            "Start Date: Inclusive\n"
            "End Date: Exclusive\n"
            "Order History: January 2024 to October 2026\n"
            "Missing Date Filter: All available data\n"
            "Relative dates must use the current date.\n"
            "Do not silently replace requested dates "
            "with available historical dates."
        )

    # ==========================================
    # BUILD PLANNER CONTEXT
    # ==========================================

    def build_planner_context(
        self,
        reference_date: date | None = None
    ) -> dict:

        return {
            "table_catalog": (
                self.build_table_catalog()
            ),

            "metric_catalog": (
                self.build_metric_catalog()
            ),

            "business_rules": (
                business_registry.generate_business_rules()
            ),

            "date_context": (
                self.build_date_context(reference_date)
            )
        }

    # ==========================================
    # BUILD SQL WRITER CONTEXT
    # ==========================================

    def build_sql_context(
        self,
        table_names: list[str],
        metric_keys: list[str]
    ) -> dict:

        metric_tables = (
            business_registry.get_required_tables(
                metric_keys
            )
        )

        required_tables = sorted(
            set(table_names) | set(metric_tables)
        )

        expanded_tables = (
            schema_registry.expand_related_tables(
                required_tables
            )
        )

        return {
            "required_tables": expanded_tables,

            "schema_context": (
                schema_registry.generate_schema_context(
                    expanded_tables
                )
            ),

            "metric_context": (
                business_registry.generate_metric_context(
                    metric_keys
                )
            ),

            "business_rules": (
                business_registry.generate_business_rules()
            ),

            "sql_dialect": "MySQL"
        }

    # ==========================================
    # FORMAT CONTEXT AS TEXT
    # ==========================================

    def format_context(
        self,
        context: dict
    ) -> str:

        sections = []

        for key, value in context.items():

            heading = key.replace(
                "_", " "
            ).upper()

            if not isinstance(value, str):

                value = json.dumps(
                    value,
                    ensure_ascii=False,
                    indent=2
                )

            sections.append(
                f"===== {heading} =====\n{value}"
            )

        return "\n\n".join(sections)


# Shared context builder
context_builder = ContextBuilder()