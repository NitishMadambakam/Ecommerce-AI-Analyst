import logging

from datetime import date
from time import perf_counter
from uuid import uuid4

from langsmith import traceable

from agents.planner_agent import planner_agent
from agents.sql_writer_agent import sql_writer_agent
from agents.sql_validator_agent import sql_validator_agent
from agents.sql_executor_agent import sql_executor_agent
from agents.explainer_agent import explainer_agent

from core.pipeline_error_handler import pipeline_error_handler

from core.pipeline_schemas import (
    PipelineResponse,
    PipelinePerformance,
    PipelineUsage
)

from core.llm_service import llm_service
from core.exceptions import EcommerceAIError


logger = logging.getLogger(__name__)


class SequentialPipeline:

    # ==========================================
    # INPUT VALIDATION
    # ==========================================

    def validate_question(self, question):

        if not isinstance(question, str):

            raise ValueError(
                "Question must be a string."
            )

        if not question.strip():

            raise ValueError(
                "Question cannot be empty."
            )

        if len(question.strip()) > 2000:

            raise ValueError(
                "Question cannot exceed 2000 characters."
            )

        return question.strip()

    # ==========================================
    # LLM USAGE MEASUREMENT
    # ==========================================

    def calculate_usage(self, usage_before):

        usage_after = llm_service.get_usage_summary()

        fields = [
            "total_requests",
            "successful_requests",
            "failed_requests",
            "input_tokens",
            "output_tokens",
            "total_tokens"
        ]

        usage = {

            field: max(
                0,
                usage_after.get(field, 0)
                - usage_before.get(field, 0)
            )

            for field in fields
        }

        return PipelineUsage(**usage)

    # ==========================================
    # MAIN PIPELINE
    # ==========================================

    @traceable(
        name="Sequential Multi-Agent Pipeline",
        run_type="chain"
    )
    def run(
        self,
        question: str,
        reference_date: date | None = None
    ) -> PipelineResponse:

        # ==========================================
        # INPUT VALIDATION
        # ==========================================

        try:

            question = self.validate_question(question)

        except ValueError as error:

            pipeline_error = (
                pipeline_error_handler.handle_invalid_input(
                    str(error)
                )
            )

            return PipelineResponse(
                question=(
                    question.strip()[:2000]
                    if isinstance(question, str)
                    and question.strip()
                    else "[Invalid input]"
                ),
                status="error",
                current_stage="input",
                message=pipeline_error.message,
                error=pipeline_error
            )

        # ==========================================
        # INITIALIZE PIPELINE STATE
        # ==========================================

        request_id = str(uuid4())

        pipeline_start = perf_counter()

        usage_before = llm_service.get_usage_summary()

        performance = PipelinePerformance()

        current_stage = "input"

        plan = None

        generation_result = None

        validation_result = None

        execution_result = None

        explanation = None

        warnings = []

        # ==========================================
        # RESPONSE BUILDER
        # ==========================================

        def build_response(
            status,
            message,
            error=None,
            clarification_question=None
        ):

            performance.total_seconds = round(
                perf_counter() - pipeline_start,
                4
            )

            return PipelineResponse(

                request_id=request_id,

                question=question,

                status=status,

                current_stage=current_stage,

                message=message,

                plan=plan,

                generation_result=generation_result,

                validation_result=validation_result,

                execution_result=execution_result,

                explanation=explanation,

                clarification_question=clarification_question,

                error=error,

                warnings=warnings,

                performance=performance,

                usage=self.calculate_usage(usage_before)
            )

        try:

            # ==========================================
            # 1. PLANNER AGENT
            # ==========================================

            current_stage = "planner"

            stage_start = perf_counter()

            try:

                plan = planner_agent.plan(
                    question=question,
                    reference_date=reference_date
                )

            finally:

                performance.planning_seconds = round(
                    perf_counter() - stage_start,
                    4
                )

            # Unsupported request

            if plan.intent == "unsupported":

                return build_response(
                    status="unsupported",
                    message=(
                        "This question is not supported "
                        "by the e-commerce analytics system."
                    )
                )

            # Clarification required

            if plan.needs_clarification:

                return build_response(
                    status="clarification",
                    message=plan.clarification_question,
                    clarification_question=(
                        plan.clarification_question
                    )
                )

            # ==========================================
            # 2. SQL WRITER AGENT
            # ==========================================

            current_stage = "sql_writer"

            stage_start = perf_counter()

            try:

                generation_result = sql_writer_agent.generate(
                    question=question,
                    plan=plan
                )

            finally:

                performance.sql_generation_seconds = round(
                    perf_counter() - stage_start,
                    4
                )

            # ==========================================
            # 3. SQL VALIDATOR AGENT
            # ==========================================

            current_stage = "sql_validator"

            stage_start = perf_counter()

            try:

                validation_result = sql_validator_agent.validate(
                    generation_result=generation_result,
                    plan=plan
                )

            finally:

                performance.sql_validation_seconds = round(
                    perf_counter() - stage_start,
                    4
                )

            warnings.extend(
                validation_result.warnings
            )

            # Stop if SQL validation fails

            if not validation_result.is_valid:

                pipeline_error = (
                    pipeline_error_handler.handle_validation_failure()
                )

                return build_response(
                    status="validation_failed",
                    message=pipeline_error.message,
                    error=pipeline_error
                )

            # ==========================================
            # 4. SQL EXECUTOR AGENT
            # ==========================================

            current_stage = "sql_executor"

            stage_start = perf_counter()

            try:

                execution_result = sql_executor_agent.execute(
                    validation_result
                )

            finally:

                performance.sql_execution_seconds = round(
                    perf_counter() - stage_start,
                    4
                )

            # Stop if database execution fails

            if not execution_result.success:

                pipeline_error = (
                    pipeline_error_handler.handle_execution_failure(
                        execution_result
                    )
                )

                return build_response(
                    status="execution_failed",
                    message=pipeline_error.message,
                    error=pipeline_error
                )

            # ==========================================
            # 5. EXPLAINER AGENT
            # ==========================================

            current_stage = "explainer"

            stage_start = perf_counter()

            try:

                explanation = explainer_agent.explain(
                    question=question,
                    plan=plan,
                    execution_result=execution_result
                )

            finally:

                performance.explanation_seconds = round(
                    perf_counter() - stage_start,
                    4
                )

            # ==========================================
            # SUCCESSFUL RESPONSE
            # ==========================================

            current_stage = "completed"

            logger.info(
                "Pipeline completed. Request ID: %s",
                request_id
            )

            return build_response(
                status="success",
                message=explanation.answer
            )

        # ==========================================
        # APPLICATION ERRORS
        # ==========================================

        except EcommerceAIError as error:

            logger.warning(
                "Pipeline failed. Stage: %s, Error: %s",
                current_stage,
                error.error_code
            )

            pipeline_error = (
                pipeline_error_handler.handle_application_error(
                    error=error,
                    stage=current_stage
                )
            )

            return build_response(
                status="error",
                message=pipeline_error.message,
                error=pipeline_error
            )

        # ==========================================
        # UNEXPECTED ERRORS
        # ==========================================

        except Exception as error:

            logger.error(
                "Unexpected pipeline error. Stage: %s, Type: %s",
                current_stage,
                type(error).__name__
            )

            pipeline_error = (
                pipeline_error_handler.handle_unexpected_error(
                    stage=current_stage
                )
            )

            return build_response(
                status="error",
                message=pipeline_error.message,
                error=pipeline_error
            )


# ==========================================
# SHARED PIPELINE INSTANCE
# ==========================================

pipeline = SequentialPipeline()