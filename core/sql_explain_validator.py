import logging

from time import perf_counter

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import get_readonly_engine

from core.sql_security_validator import (
    sql_security_validator
)

from core.exceptions import SQLValidationError


logger = logging.getLogger(__name__)


class SQLExplainValidator:

    # ==========================================
    # GENERATE EXECUTION PLAN
    # ==========================================

    def get_execution_plan(self, sql: str) -> list[dict]:

        # Recheck statement security before
        # sending anything to MySQL.

        sql_security_validator.validate(sql)

        engine = None

        start_time = perf_counter()

        try:

            engine = get_readonly_engine()

            with engine.connect() as connection:

                result = connection.execute(
                    text(f"EXPLAIN {sql}")
                )

                execution_plan = [
                    dict(row)
                    for row in result.mappings()
                ]

            elapsed = perf_counter() - start_time

            logger.info(
                "EXPLAIN completed | Plan rows: %s "
                "| Latency: %.3f seconds",
                len(execution_plan),
                elapsed
            )

            return execution_plan

        except SQLAlchemyError as error:

            logger.error(
                "EXPLAIN failed: %s",
                type(error).__name__
            )

            raise SQLValidationError(
                "MySQL could not validate the query."
            ) from error

        finally:

            if engine is not None:

                engine.dispose()

    # ==========================================
    # ANALYZE EXECUTION PLAN
    # ==========================================

    def analyze_plan(
        self,
        execution_plan: list[dict]
    ) -> list[str]:

        warnings = []

        for step in execution_plan:

            table = step.get("table") or "Unknown"

            access_type = step.get("type")

            estimated_rows = int(
                step.get("rows") or 0
            )

            extra = str(
                step.get("Extra") or ""
            )

            # Full table scan

            if (
                access_type == "ALL"
                and estimated_rows >= 10000
            ):

                warnings.append(
                    f"Full table scan detected on "
                    f"'{table}' "
                    f"(estimated rows: "
                    f"{estimated_rows:,})."
                )

            # Large estimated row scan

            if estimated_rows >= 100000:

                warnings.append(
                    f"Large estimated row scan on "
                    f"'{table}': "
                    f"{estimated_rows:,} rows."
                )

            # Temporary table

            if "Using temporary" in extra:

                warnings.append(
                    f"Temporary table usage "
                    f"detected for '{table}'."
                )

            # Additional sorting

            if "Using filesort" in extra:

                warnings.append(
                    f"Additional sorting detected "
                    f"for '{table}'."
                )

        # Remove duplicate warnings

        return list(dict.fromkeys(warnings))

    # ==========================================
    # COMPLETE EXPLAIN VALIDATION
    # ==========================================

    def validate(self, sql: str) -> dict:

        execution_plan = self.get_execution_plan(
            sql
        )

        if not execution_plan:

            raise SQLValidationError(
                "MySQL returned an empty "
                "execution plan."
            )

        warnings = self.analyze_plan(
            execution_plan
        )

        return {
            "is_valid": True,
            "execution_plan": execution_plan,
            "warnings": warnings
        }


# Shared validator instance

sql_explain_validator = SQLExplainValidator()