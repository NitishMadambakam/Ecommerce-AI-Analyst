import logging

from time import perf_counter

from langsmith import traceable

from core.agent_schemas import (
    SQLValidationResult,
    QueryExecutionResult
)

from database.query_executor import query_executor

from core.result_serializer import result_serializer

from core.exceptions import (
    EcommerceAIError,
    SQLValidationError
)


logger = logging.getLogger(__name__)


class SQLExecutorAgent:

    # ==========================================
    # INPUT VALIDATION
    # ==========================================

    def validate_input(self, validation_result):

        if not isinstance(
            validation_result,
            SQLValidationResult
        ):

            raise SQLValidationError(
                "Invalid SQL validation result."
            )

        if not validation_result.is_valid:

            raise SQLValidationError(
                "Cannot execute SQL that failed validation."
            )

        if not validation_result.validated_sql:

            raise SQLValidationError(
                "Validated SQL is missing."
            )

        if not validation_result.validated_sql.strip():

            raise SQLValidationError(
                "Validated SQL cannot be empty."
            )

        if validation_result.errors:

            raise SQLValidationError(
                "Validation result contains errors."
            )

    # ==========================================
    # BUILD FAILED RESULT
    # ==========================================

    def build_failed_result(
        self,
        error_message,
        start_time
    ):

        return QueryExecutionResult(
            success=False,
            columns=[],
            rows=[],
            row_count=0,
            execution_time_seconds=round(
                perf_counter() - start_time, 4
            ),
            error=error_message
        )

    # ==========================================
    # EXECUTOR AGENT
    # ==========================================

    @traceable(
        name="SQL Executor Agent",
        run_type="chain"
    )
    def execute(
        self,
        validation_result: SQLValidationResult
    ) -> QueryExecutionResult:

        start_time = perf_counter()

        current_stage = "Input Validation"

        try:

            # 1. Validate input

            self.validate_input(
                validation_result
            )

            # 2. Retrieve approved SQL

            sql = validation_result.validated_sql

            # 3. Execute query

            current_stage = "Query Execution"

            raw_result = query_executor.execute(
                sql
            )

            # 4. Serialize database results

            current_stage = "Result Serialization"

            serialized_result = (
                result_serializer.serialize_result(
                    raw_result
                )
            )

            # 5. Build structured response

            current_stage = "Response Construction"

            execution_result = QueryExecutionResult(
                success=True,
                columns=serialized_result["columns"],
                rows=serialized_result["rows"],
                row_count=serialized_result["row_count"],
                execution_time_seconds=(
                    serialized_result[
                        "execution_time_seconds"
                    ]
                ),
                error=None
            )

            elapsed = perf_counter() - start_time

            logger.info(
                "SQL Executor completed | "
                "Status: Success | "
                "Rows: %s | "
                "Columns: %s | "
                "Agent Latency: %.3f seconds",
                execution_result.row_count,
                len(execution_result.columns),
                elapsed
            )

            return execution_result

        # ======================================
        # EXPECTED APPLICATION ERRORS
        # ======================================

        except EcommerceAIError as error:

            logger.warning(
                "SQL execution failed | "
                "Stage: %s | Error: %s",
                current_stage,
                error.error_code
            )

            return self.build_failed_result(
                error_message=(
                    f"{error.error_code}: {str(error)}"
                ),
                start_time=start_time
            )

        # ======================================
        # UNEXPECTED ERRORS
        # ======================================

        except Exception as error:

            logger.error(
                "Unexpected execution failure | "
                "Stage: %s | Error: %s",
                current_stage,
                type(error).__name__
            )

            return self.build_failed_result(
                error_message=(
                    f"{current_stage}: "
                    "Unexpected execution error."
                ),
                start_time=start_time
            )


# Shared executor agent instance

sql_executor_agent = SQLExecutorAgent()