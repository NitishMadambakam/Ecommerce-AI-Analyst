from core.pipeline_schemas import PipelineError

from core.exceptions import EcommerceAIError


class PipelineErrorHandler:

    EXECUTION_ERRORS = {

        "QUERY_TIMEOUT": {
            "message": (
                "The query exceeded the execution time limit. "
                "Try narrowing your question."
            ),
            "retryable": False
        },

        "DATABASE_CONNECTION_ERROR": {
            "message": (
                "The database is temporarily unavailable. "
                "Please try again later."
            ),
            "retryable": True
        },

        "SQL_VALIDATION_ERROR": {
            "message": (
                "The query did not pass security validation."
            ),
            "retryable": False
        },

        "QUERY_EXECUTION_ERROR": {
            "message": (
                "The database query could not be completed."
            ),
            "retryable": False
        }
    }

    # ==========================================
    # INVALID INPUT
    # ==========================================

    def handle_invalid_input(self, message):

        return PipelineError(
            error_code="INVALID_INPUT",
            message=message,
            stage="input",
            retryable=False
        )

    # ==========================================
    # SQL VALIDATION FAILURE
    # ==========================================

    def handle_validation_failure(self):

        return PipelineError(
            error_code="SQL_VALIDATION_ERROR",
            message="The generated query failed validation.",
            stage="sql_validator",
            retryable=False
        )

    # ==========================================
    # DATABASE EXECUTION FAILURE
    # ==========================================

    def handle_execution_failure(self, execution_result):

        raw_error = execution_result.error or ""

        error_code = raw_error.partition(":")[0].strip()

        if error_code not in self.EXECUTION_ERRORS:

            error_code = "QUERY_EXECUTION_ERROR"

        config = self.EXECUTION_ERRORS[error_code]

        return PipelineError(
            error_code=error_code,
            message=config["message"],
            stage="sql_executor",
            retryable=config["retryable"]
        )

    # ==========================================
    # APPLICATION ERROR
    # ==========================================

    def handle_application_error(self, error, stage):

        if not isinstance(error, EcommerceAIError):

            return self.handle_unexpected_error(stage)

        return PipelineError(
            error_code=error.error_code,
            message=error.default_message,
            stage=stage,
            retryable=error.retryable
        )

    # ==========================================
    # UNEXPECTED ERROR
    # ==========================================

    def handle_unexpected_error(self, stage):

        return PipelineError(
            error_code="APPLICATION_ERROR",
            message="An unexpected application error occurred.",
            stage=stage,
            retryable=False
        )


pipeline_error_handler = PipelineErrorHandler()