import logging

from datetime import date
from time import perf_counter
from uuid import uuid4

from langsmith import traceable

from workflow.graph_state import (
    GraphState,
    create_initial_state
)

from workflow.compiled_graph import (
    get_compiled_graph
)

from core.pipeline_schemas import (
    PipelineResponse,
    PipelinePerformance,
    PipelineUsage
)

from core.pipeline_error_handler import (
    pipeline_error_handler
)

from core.llm_service import llm_service

from core.exceptions import EcommerceAIError


logger = logging.getLogger(__name__)


# ==========================================
# WORKFLOW EXECUTION SERVICE
# ==========================================

class GraphService:

    RECURSION_LIMIT = 25

    # ==========================================
    # 1. CALCULATE TOKEN USAGE
    # ==========================================

    def calculate_usage(
        self,
        usage_before
    ) -> PipelineUsage:

        usage_after = (
            llm_service.get_usage_summary()
        )

        fields = [
            "total_requests",
            "successful_requests",
            "failed_requests",
            "input_tokens",
            "output_tokens",
            "total_tokens"
        ]

        usage = {}

        for field in fields:

            usage[field] = max(
                0,
                usage_after.get(field, 0)
                - usage_before.get(field, 0)
            )

        return PipelineUsage(**usage)

    # ==========================================
    # 2. BUILD PIPELINE RESPONSE
    # ==========================================

    def build_response(
        self,
        state: GraphState,
        start_time: float
    ) -> PipelineResponse:

        performance = state[
            "performance"
        ].model_copy(deep=True)

        performance.total_seconds = round(
            perf_counter() - start_time,
            4
        )

        usage = self.calculate_usage(
            state["usage_before"]
        )

        status = state["status"]

        message = state["message"]

        error = state["error"]

        # Handle unexpected workflow termination.

        if status is None:

            error = (
                pipeline_error_handler
                .handle_unexpected_error(
                    state["current_stage"]
                )
            )

            status = "error"

            message = error.message

        return PipelineResponse(

            request_id=state["request_id"],

            question=state["question"],

            status=status,

            current_stage=state["current_stage"],

            message=message,

            plan=state["plan"],

            generation_result=(
                state["generation_result"]
            ),

            validation_result=(
                state["validation_result"]
            ),

            execution_result=(
                state["execution_result"]
            ),

            explanation=state["explanation"],

            clarification_question=(
                state["clarification_question"]
            ),

            error=error,

            warnings=state["warnings"],

            performance=performance,

            usage=usage
        )

    # ==========================================
    # 3. HANDLE INVALID INPUT
    # ==========================================

    def build_invalid_input_response(
        self,
        question,
        error,
        start_time
    ) -> PipelineResponse:

        safe_question = (
            question.strip()[:2000]
            if isinstance(question, str)
            else ""
        )

        if not safe_question:

            safe_question = "[Invalid input]"

        pipeline_error = (
            pipeline_error_handler
            .handle_invalid_input(str(error))
        )

        return PipelineResponse(

            request_id=str(uuid4()),

            question=safe_question,

            status="error",

            current_stage="input",

            message=pipeline_error.message,

            error=pipeline_error,

            performance=PipelinePerformance(
                total_seconds=round(
                    perf_counter() - start_time,
                    4
                )
            ),

            usage=PipelineUsage()
        )

    # ==========================================
    # 4. EXECUTE WORKFLOW
    # ==========================================

    @traceable(
        name="Ecommerce LangGraph Workflow",
        run_type="chain"
    )
    def run(
        self,
        question: str,
        reference_date: date | None = None,
        max_sql_retries: int = 2
    ) -> PipelineResponse:

        start_time = perf_counter()

        # ==========================================
        # INITIALIZE STATE
        # ==========================================

        try:

            state = create_initial_state(
                question=question,
                reference_date=reference_date,
                max_sql_retries=max_sql_retries
            )

        except ValueError as error:

            return self.build_invalid_input_response(
                question=question,
                error=error,
                start_time=start_time
            )

        # ==========================================
        # EXECUTE COMPILED GRAPH
        # ==========================================

        try:

            state["usage_before"] = (
                llm_service.get_usage_summary()
            )

            graph = get_compiled_graph()

            final_state = graph.invoke(
                state,
                config={
                    "recursion_limit": (
                        self.RECURSION_LIMIT
                    )
                }
            )

            logger.info(
                "Workflow completed. "
                "Request ID: %s | Status: %s",
                final_state["request_id"],
                final_state["status"]
            )

            return self.build_response(
                state=final_state,
                start_time=start_time
            )

        # ==========================================
        # APPLICATION ERROR HANDLING
        # ==========================================

        except EcommerceAIError as error:

            pipeline_error = (
                pipeline_error_handler
                .handle_application_error(
                    error,
                    state["current_stage"]
                )
            )

        # ==========================================
        # UNEXPECTED ERROR HANDLING
        # ==========================================

        except Exception:

            logger.exception(
                "Unexpected workflow failure."
            )

            pipeline_error = (
                pipeline_error_handler
                .handle_unexpected_error(
                    state["current_stage"]
                )
            )

        # ==========================================
        # BUILD FAILURE RESPONSE
        # ==========================================

        state["status"] = "error"

        state["error"] = pipeline_error

        state["message"] = pipeline_error.message

        return self.build_response(
            state=state,
            start_time=start_time
        )


# Shared workflow execution service

graph_service = GraphService()