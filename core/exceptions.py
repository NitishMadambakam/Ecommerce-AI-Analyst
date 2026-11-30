class EcommerceAIError(Exception):
    """Base exception for the application."""

    error_code = "APPLICATION_ERROR"
    status_code = 500
    retryable = False
    default_message = "An unexpected application error occurred."

    def __init__(self, message=None):

        self.message = (
            message
            if message is not None
            else self.default_message
        )

        super().__init__(self.message)

    def to_dict(self):

        return {
            "error_code": self.error_code,
            "message": self.message,
            "retryable": self.retryable
        }


# ==========================================
# CONFIGURATION ERRORS
# ==========================================

class ConfigurationError(EcommerceAIError):

    error_code = "CONFIGURATION_ERROR"
    status_code = 500
    default_message = "Application configuration is invalid."


# ==========================================
# LLM ERRORS
# ==========================================

class LLMError(EcommerceAIError):

    error_code = "LLM_ERROR"
    status_code = 502
    default_message = "An AI service error occurred."


class LLMAuthenticationError(LLMError):

    error_code = "LLM_AUTHENTICATION_ERROR"
    status_code = 503
    default_message = "Unable to authenticate with the AI service."


class RateLimitExceededError(LLMError):

    error_code = "RATE_LIMIT_EXCEEDED"
    status_code = 429
    retryable = True
    default_message = "Usage limit reached. Please try again later."


class LLMTimeoutError(LLMError):

    error_code = "LLM_TIMEOUT"
    status_code = 504
    retryable = True
    default_message = "The AI service took too long to respond."


class LLMResponseError(LLMError):

    error_code = "INVALID_LLM_RESPONSE"
    status_code = 502
    retryable = True
    default_message = "The AI service returned an invalid response."


class LLMServiceUnavailableError(LLMError):

    error_code = "LLM_SERVICE_UNAVAILABLE"
    status_code = 503
    retryable = True
    default_message = "The AI service is temporarily unavailable."


# ==========================================
# AGENT ERRORS
# ==========================================

class PlanningError(EcommerceAIError):

    error_code = "PLANNING_ERROR"
    status_code = 422
    default_message = "Unable to understand the requested analysis."


class SQLGenerationError(EcommerceAIError):

    error_code = "SQL_GENERATION_ERROR"
    status_code = 502
    default_message = "Unable to generate a valid SQL query."


class SQLValidationError(EcommerceAIError):

    error_code = "SQL_VALIDATION_ERROR"
    status_code = 422
    default_message = "The generated SQL query failed validation."


class ExplanationError(EcommerceAIError):

    error_code = "EXPLANATION_ERROR"
    status_code = 502
    default_message = "Unable to explain the query results."


# ==========================================
# DATABASE ERRORS
# ==========================================

class DatabaseError(EcommerceAIError):

    error_code = "DATABASE_ERROR"
    status_code = 500
    default_message = "A database error occurred."


class DatabaseConnectionError(DatabaseError):

    error_code = "DATABASE_CONNECTION_ERROR"
    status_code = 503
    retryable = True
    default_message = "Unable to connect to the database."


class QueryExecutionError(DatabaseError):

    error_code = "QUERY_EXECUTION_ERROR"
    status_code = 500
    default_message = "Unable to execute the database query."


class QueryTimeoutError(DatabaseError):

    error_code = "QUERY_TIMEOUT"
    status_code = 504
    default_message = "The database query exceeded its execution time limit."


# ==========================================
# WORKFLOW ERRORS
# ==========================================

class WorkflowError(EcommerceAIError):

    error_code = "WORKFLOW_ERROR"
    status_code = 500
    default_message = "Unable to complete the requested analysis."


class MaximumRetriesExceededError(WorkflowError):

    error_code = "MAXIMUM_RETRIES_EXCEEDED"
    status_code = 502
    default_message = "The analysis could not be completed after multiple attempts."