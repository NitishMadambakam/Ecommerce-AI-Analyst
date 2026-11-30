from backend.schemas.response import AnalyticsResponse


# ==========================================
# ERROR CODE MAPPING
# ==========================================

ERROR_STATUS_MAP = {
    "INVALID_INPUT": 422,
    "PLANNING_ERROR": 422,
    "SQL_VALIDATION_ERROR": 422,

    "RATE_LIMIT_EXCEEDED": 429,

    "APPLICATION_ERROR": 500,
    "ANALYTICS_SERVICE_ERROR": 500,
    "CONFIGURATION_ERROR": 500,
    "DATABASE_ERROR": 500,
    "QUERY_EXECUTION_ERROR": 500,
    "WORKFLOW_ERROR": 500,

    "LLM_ERROR": 502,
    "INVALID_LLM_RESPONSE": 502,
    "SQL_GENERATION_ERROR": 502,
    "EXPLANATION_ERROR": 502,
    "MAXIMUM_RETRIES_EXCEEDED": 502,

    "DATABASE_CONNECTION_ERROR": 503,
    "LLM_AUTHENTICATION_ERROR": 503,
    "LLM_SERVICE_UNAVAILABLE": 503,

    "QUERY_TIMEOUT": 504,
    "LLM_TIMEOUT": 504
}


# ==========================================
# WORKFLOW STATUS MAPPING
# ==========================================

WORKFLOW_STATUS_MAP = {
    "success": 200,
    "clarification": 200,
    "unsupported": 422,
    "validation_failed": 422,
    "execution_failed": 500,
    "error": 500
}


# ==========================================
# STATUS MAPPER
# ==========================================

class StatusMapper:

    def get_status_code(
        self,
        response: AnalyticsResponse
    ) -> int:

        if not isinstance(response, AnalyticsResponse):

            raise TypeError(
                "Expected an AnalyticsResponse instance."
            )

        if response.status in (
            "success",
            "clarification"
        ):

            return 200

        if response.error is not None:

            error_code = response.error.error_code

            if error_code in ERROR_STATUS_MAP:

                return ERROR_STATUS_MAP[error_code]

        return WORKFLOW_STATUS_MAP.get(
            response.status,
            500
        )


# ==========================================
# SHARED INSTANCE
# ==========================================

status_mapper = StatusMapper()