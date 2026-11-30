from decimal import Decimal

from core.agent_schemas import ExplanationResult

from core.result_context_builder import (
    result_context_builder
)

from core.exceptions import ExplanationError


class ExplanationValidator:

    MAX_INSIGHTS = 3

    CATEGORICAL_TYPES = {
        "categorical",
        "boolean",
        "date",
        "period"
    }

    # ==========================================
    # VALIDATE RESPONSE
    # ==========================================

    def validate_response(self, result):

        if not isinstance(result, ExplanationResult):

            raise ExplanationError(
                "Invalid explanation response."
            )

        if not result.answer.strip():

            raise ExplanationError(
                "Explanation answer cannot be empty."
            )

    # ==========================================
    # CLEAN TEXT LIST
    # ==========================================

    def clean_text_list(self, values):

        cleaned = []

        for value in values:

            value = value.strip()

            if value and value not in cleaned:

                cleaned.append(value)

        return cleaned

    # ==========================================
    # COLUMN TYPES
    # ==========================================

    def get_column_types(self, context):

        return {
            column["name"]: column["type"]

            for column in context[
                "result"
            ]["column_metadata"]
        }

    # ==========================================
    # PIE CHART VALIDATION
    # ==========================================

    def validate_pie_values(
        self,
        rows,
        y_axis
    ):

        values = []

        for row in rows:

            value = row.get(y_axis)

            if not result_context_builder.is_numeric(
                value
            ):

                return False

            number = Decimal(str(value))

            if number < 0:

                return False

            values.append(number)

        return bool(values) and sum(values) > 0

    # ==========================================
    # CHART VALIDATION
    # ==========================================

    def validate_chart(
        self,
        result,
        context
    ):

        chart_type = result.chart_type

        x_axis = result.x_axis

        y_axis = result.y_axis

        result_context = context["result"]

        columns = result_context["columns"]

        rows = result_context["rows"]

        column_types = self.get_column_types(
            context
        )

        # No visualization

        if chart_type == "none":

            return True

        # Empty results

        if not rows or not columns:

            return False

        # Table

        if chart_type == "table":

            return True

        # Validate Y-axis

        if y_axis not in columns:

            return False

        if column_types.get(y_axis) != "numeric":

            return False

        # KPI

        if chart_type == "kpi":

            return (
                result_context["total_returned_rows"] == 1
                and len(columns) == 1
                and x_axis is None
                and result_context_builder.is_numeric(
                    rows[0].get(y_axis)
                )
            )

        # Validate X-axis

        if x_axis not in columns:

            return False

        if x_axis == y_axis:

            return False

        x_type = column_types.get(x_axis)

        # Bar chart

        if chart_type == "bar":

            return x_type in self.CATEGORICAL_TYPES

        # Line chart

        if chart_type == "line":

            return x_type in {
                "date",
                "period"
            }

        # Scatter chart

        if chart_type == "scatter":

            return x_type == "numeric"

        # Pie chart

        if chart_type == "pie":

            if result_context["context_truncated"]:

                return False

            if x_type not in {
                "categorical",
                "boolean"
            }:

                return False

            return self.validate_pie_values(
                rows,
                y_axis
            )

        return False

    # ==========================================
    # SAFE CHART FALLBACK
    # ==========================================

    def get_fallback_chart(self, context):

        result_context = context["result"]

        if (
            result_context["rows"]
            and result_context["columns"]
        ):

            return {
                "chart_type": "table",
                "chart_title": "Query Results",
                "x_axis": None,
                "y_axis": None
            }

        return {
            "chart_type": "none",
            "chart_title": None,
            "x_axis": None,
            "y_axis": None
        }

    # ==========================================
    # NORMALIZE CHART
    # ==========================================

    def normalize_chart(
        self,
        result,
        context
    ):

        if not self.validate_chart(
            result,
            context
        ):

            return self.get_fallback_chart(
                context
            )

        if result.chart_type == "none":

            return {
                "chart_type": "none",
                "chart_title": None,
                "x_axis": None,
                "y_axis": None
            }

        chart_title = (
            result.chart_title or ""
        ).strip()

        if not chart_title:

            chart_title = "Query Results"

        if result.chart_type == "table":

            return {
                "chart_type": "table",
                "chart_title": chart_title,
                "x_axis": None,
                "y_axis": None
            }

        return {
            "chart_type": result.chart_type,
            "chart_title": chart_title,
            "x_axis": result.x_axis,
            "y_axis": result.y_axis
        }

    # ==========================================
    # MAIN VALIDATION
    # ==========================================

    def validate(
        self,
        result: ExplanationResult,
        context: dict
    ) -> ExplanationResult:

        self.validate_response(result)

        insights = self.clean_text_list(
            result.insights
        )[:self.MAX_INSIGHTS]

        limitations = self.clean_text_list(
            context.get("limitations", [])
            + result.limitations
        )

        chart = self.normalize_chart(
            result,
            context
        )

        return ExplanationResult(
            answer=result.answer.strip(),
            insights=insights,
            chart_type=chart["chart_type"],
            chart_title=chart["chart_title"],
            x_axis=chart["x_axis"],
            y_axis=chart["y_axis"],
            limitations=limitations
        )


# Shared validator instance

explanation_validator = ExplanationValidator()