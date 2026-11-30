import os
import json
import re

from decimal import Decimal, InvalidOperation
from dotenv import load_dotenv

from core.agent_schemas import (
    QueryPlan,
    QueryExecutionResult
)

from core.business_registry import business_registry


load_dotenv()


class ResultContextBuilder:

    SENSITIVE_COLUMNS = {
        "email",
        "email_address",
        "first_name",
        "last_name",
        "full_name",
        "customer_name",
        "phone",
        "phone_number",
        "mobile",
        "mobile_number",
        "address",
        "password",
        "customer_id"
    }

    # ==========================================
    # INITIALIZATION
    # ==========================================

    def __init__(self):

        self.max_context_rows = int(
            os.getenv(
                "EXPLAINER_MAX_CONTEXT_ROWS",
                50
            )
        )

        if self.max_context_rows <= 0:

            raise ValueError(
                "Maximum context rows must be positive."
            )

    # ==========================================
    # INPUT VALIDATION
    # ==========================================

    def validate_input(
        self,
        question,
        plan,
        execution_result
    ):

        if not isinstance(question, str):

            raise TypeError(
                "Question must be a string."
            )

        if not question.strip():

            raise ValueError(
                "Question cannot be empty."
            )

        if not isinstance(plan, QueryPlan):

            raise TypeError(
                "Invalid query plan."
            )

        if not isinstance(
            execution_result,
            QueryExecutionResult
        ):

            raise TypeError(
                "Invalid query execution result."
            )

        if not execution_result.success:

            raise ValueError(
                "Cannot prepare context for "
                "failed execution."
            )

    # ==========================================
    # SENSITIVE COLUMN DETECTION
    # ==========================================

    def is_sensitive_column(self, column):

        normalized = re.sub(
            r"[^a-z0-9]+",
            "_",
            column.lower()
        ).strip("_")

        return any(
            normalized == sensitive
            or normalized.endswith(
                "_" + sensitive
            )
            for sensitive in self.SENSITIVE_COLUMNS
        )

    # ==========================================
    # NUMERIC VALUE DETECTION
    # ==========================================

    def is_numeric(self, value):

        if value is None:

            return False

        if isinstance(value, bool):

            return False

        if isinstance(value, (int, float, str)):

            try:

                number = Decimal(str(value))

                return number.is_finite()

            except (
                InvalidOperation,
                ValueError
            ):

                return False

        return False

    # ==========================================
    # COLUMN TYPE DETECTION
    # ==========================================

    def infer_column_type(self, values):

        non_null_values = [
            value
            for value in values
            if value is not None
        ]

        if not non_null_values:

            return "unknown"

        if all(
            isinstance(value, bool)
            for value in non_null_values
        ):

            return "boolean"

        if all(
            self.is_numeric(value)
            for value in non_null_values
        ):

            return "numeric"

        if all(
            isinstance(value, str)
            and re.fullmatch(
                r"\d{4}-\d{2}-\d{2}"
                r"(?:T\d{2}:\d{2}:\d{2}.*)?",
                value
            )
            for value in non_null_values
        ):

            return "date"

        if all(
            isinstance(value, str)
            and re.fullmatch(
                r"\d{4}-\d{2}",
                value
            )
            for value in non_null_values
        ):

            return "period"

        return "categorical"

    # ==========================================
    # COLUMN METADATA
    # ==========================================

    def build_column_metadata(
        self,
        columns,
        rows
    ):

        metadata = []

        for column in columns:

            values = [
                row.get(column)
                for row in rows
            ]

            metadata.append({
                "name": column,
                "type": self.infer_column_type(
                    values
                ),
                "null_count": sum(
                    value is None
                    for value in values
                )
            })

        return metadata

    # ==========================================
    # PREPARE RESULT ROWS
    # ==========================================

    def prepare_rows(
        self,
        execution_result
    ):

        excluded_columns = [
            column
            for column in execution_result.columns
            if self.is_sensitive_column(column)
        ]

        allowed_columns = [
            column
            for column in execution_result.columns
            if column not in excluded_columns
        ]

        prepared_rows = [
            {
                column: row.get(column)
                for column in allowed_columns
            }
            for row in execution_result.rows[
                :self.max_context_rows
            ]
        ]

        return {
            "columns": allowed_columns,
            "rows": prepared_rows,
            "excluded_columns": excluded_columns
        }

    # ==========================================
    # BUILD EXPLAINER CONTEXT
    # ==========================================

    def build_context(
        self,
        question: str,
        plan: QueryPlan,
        execution_result: QueryExecutionResult
    ) -> dict:

        self.validate_input(
            question,
            plan,
            execution_result
        )

        prepared = self.prepare_rows(
            execution_result
        )

        columns = prepared["columns"]

        rows = prepared["rows"]

        limitations = []

        # Context truncation

        context_truncated = (
            execution_result.row_count > len(rows)
        )

        if context_truncated:

            limitations.append(
                f"Only the first {len(rows)} of "
                f"{execution_result.row_count} returned "
                "rows are included in the explanation context."
            )

        # Sensitive columns

        if prepared["excluded_columns"]:

            limitations.append(
                "Potentially sensitive columns were "
                "excluded from the explanation context."
            )

        # Empty results

        if execution_result.row_count == 0:

            limitations.append(
                "The query returned no matching records."
            )

        # Business metric definitions

        metric_context = (
            business_registry.generate_metric_context(
                plan.metrics
            )
            if plan.metrics
            else ""
        )

        return {
            "question": question.strip(),

            "query_plan": plan.model_dump(
                mode="json"
            ),

            "metric_context": metric_context,

            "business_rules": (
                business_registry.generate_business_rules()
            ),

            "result": {
                "columns": columns,

                "column_metadata": (
                    self.build_column_metadata(
                        columns,
                        rows
                    )
                ),

                "rows": rows,

                "total_returned_rows": (
                    execution_result.row_count
                ),

                "context_row_count": len(rows),

                "context_truncated": context_truncated,

                "excluded_columns": (
                    prepared["excluded_columns"]
                ),

                "execution_time_seconds": (
                    execution_result.execution_time_seconds
                )
            },

            "limitations": limitations
        }

    # ==========================================
    # FORMAT CONTEXT FOR LLM
    # ==========================================

    def format_context(self, context: dict) -> str:

        return json.dumps(
            context,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )


# Shared context builder

result_context_builder = ResultContextBuilder()