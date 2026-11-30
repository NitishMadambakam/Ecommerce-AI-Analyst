import math

from decimal import Decimal

from datetime import date, datetime, time


class ResultSerializer:

    # ==========================================
    # SERIALIZE INDIVIDUAL VALUE
    # ==========================================

    def serialize_value(self, value):

        if value is None:

            return None

        if isinstance(value, bool):

            return value

        if isinstance(value, int):

            return value

        if isinstance(value, float):

            if not math.isfinite(value):

                raise ValueError(
                    "Non-finite numeric value."
                )

            return value

        if isinstance(value, Decimal):

            if not value.is_finite():

                raise ValueError(
                    "Non-finite decimal value."
                )

            return format(value, "f")

        if isinstance(value, (datetime, date, time)):

            return value.isoformat()

        if isinstance(value, str):

            return value

        raise TypeError(
            f"Unsupported result data type: "
            f"{type(value).__name__}"
        )

    # ==========================================
    # SERIALIZE SINGLE ROW
    # ==========================================

    def serialize_row(self, row: dict) -> dict:

        if not isinstance(row, dict):

            raise TypeError(
                "Result row must be a dictionary."
            )

        return {
            column: self.serialize_value(value)
            for column, value in row.items()
        }

    # ==========================================
    # SERIALIZE MULTIPLE ROWS
    # ==========================================

    def serialize_rows(self, rows: list) -> list[dict]:

        if not isinstance(rows, list):

            raise TypeError(
                "Result rows must be a list."
            )

        return [
            self.serialize_row(row)
            for row in rows
        ]

    # ==========================================
    # SERIALIZE COMPLETE RESULT
    # ==========================================

    def serialize_result(self, result: dict) -> dict:

        return {
            "columns": result["columns"],
            "rows": self.serialize_rows(
                result["rows"]
            ),
            "row_count": result["row_count"],
            "execution_time_seconds": (
                result["execution_time_seconds"]
            )
        }


# Shared serializer instance

result_serializer = ResultSerializer()