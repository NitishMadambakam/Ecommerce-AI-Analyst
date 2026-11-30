from core.pipeline_schemas import PipelineResponse

from backend.schemas.response import (
    AnalyticsResponse,
    AnalyticsData,
    AnalyticsError,
    AnalyticsPerformance,
    AnalyticsUsage,
    ChartRecommendation
)


# ==========================================
# RESPONSE MAPPER
# ==========================================

class ResponseMapper:

    def map_response(
        self,
        response: PipelineResponse
    ) -> AnalyticsResponse:

        if not isinstance(response, PipelineResponse):

            raise TypeError(
                "Expected a PipelineResponse instance."
            )

        # ==========================================
        # DEFAULT VALUES
        # ==========================================

        answer = None

        sql = None

        data = None

        chart = ChartRecommendation()

        insights = []

        limitations = []

        error = None

        # ==========================================
        # SUCCESSFUL RESPONSE
        # ==========================================

        if response.status == "success":

            # Validated SQL only.

            if (
                response.validation_result
                and response.validation_result.is_valid
            ):

                sql = (
                    response.validation_result
                    .validated_sql
                )

            # Query execution data.

            if (
                response.execution_result
                and response.execution_result.success
            ):

                execution = response.execution_result

                data = AnalyticsData(
                    columns=execution.columns.copy(),
                    rows=[
                        row.copy()
                        for row in execution.rows
                    ],
                    row_count=execution.row_count
                )

            # Explanation and visualization.

            if response.explanation:

                explanation = response.explanation

                answer = explanation.answer

                insights = explanation.insights.copy()

                limitations = (
                    explanation.limitations.copy()
                )

                chart = ChartRecommendation(
                    chart_type=explanation.chart_type,
                    chart_title=explanation.chart_title,
                    x_axis=explanation.x_axis,
                    y_axis=explanation.y_axis
                )

        # ==========================================
        # ERROR RESPONSE
        # ==========================================

        if response.error:

            error = AnalyticsError(
                error_code=response.error.error_code,
                message=response.error.message,
                stage=response.error.stage,
                retryable=response.error.retryable
            )

        # ==========================================
        # PERFORMANCE
        # ==========================================

        performance = AnalyticsPerformance(
            **response.performance.model_dump()
        )

        # ==========================================
        # TOKEN USAGE
        # ==========================================

        usage = AnalyticsUsage(
            **response.usage.model_dump()
        )

        # ==========================================
        # FINAL API RESPONSE
        # ==========================================

        return AnalyticsResponse(
            request_id=response.request_id,
            question=response.question,
            status=response.status,
            message=response.message,
            answer=answer,
            sql=sql,
            data=data,
            chart=chart,
            insights=insights,
            warnings=response.warnings.copy(),
            limitations=limitations,
            clarification_question=(
                response.clarification_question
            ),
            performance=performance,
            usage=usage,
            error=error
        )


# ==========================================
# SHARED INSTANCE
# ==========================================

response_mapper = ResponseMapper()