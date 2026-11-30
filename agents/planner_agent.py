import logging

from datetime import date
from time import perf_counter

from langsmith import traceable

from core.agent_schemas import QueryPlan
from core.context_builder import context_builder
from core.llm_service import llm_service

from core.retry_handler import retry_handler

from core.exceptions import (
    EcommerceAIError,
    PlanningError
)

from prompts.planner_prompt import build_planner_prompt

from core.plan_validator import plan_validator


logger = logging.getLogger(__name__)


class PlannerAgent:

    # ==========================================
    # VALIDATE USER QUESTION
    # ==========================================

    def _validate_question(
        self,
        question: str
    ):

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

    # ==========================================
    # GENERATE QUERY PLAN
    # ==========================================

    @traceable(
        name="Planner Agent",
        run_type="chain"
    )
    def plan(
        self,
        question: str,
        reference_date: date | None = None
    ) -> QueryPlan:

        self._validate_question(question)

        question = question.strip()

        start_time = perf_counter()

        try:

            # 1. Build planner context

            context = (
                context_builder.build_planner_context(
                    reference_date=reference_date
                )
            )

            # 2. Format context

            formatted_context = (
                context_builder.format_context(
                    context
                )
            )

            # 3. Build planner prompt

            prompt = build_planner_prompt(
                question=question,
                context=formatted_context
            )

            # 4. Invoke Gemini

            query_plan = retry_handler.execute(
                llm_service.invoke_structured,
                    prompt=prompt,
                    schema=QueryPlan
            )

            # 5. Verify response type

            if not isinstance(
                query_plan,
                QueryPlan
            ):

                raise PlanningError(
                    "Invalid query plan returned."
                )
            # Validate and normalize the generated query plan

            query_plan = plan_validator.validate(
                query_plan
            )

            # 6. Calculate execution time

            elapsed = (
                perf_counter() - start_time
            )

            logger.info(
                "Planner completed | Intent: %s | "
                "Metrics: %s | Latency: %.2f seconds",
                query_plan.intent,
                len(query_plan.metrics),
                elapsed
            )

            # 7. Return query plan

            return query_plan

        except EcommerceAIError:

            raise

        except Exception as error:

            logger.error(
                "Planner failed: %s",
                type(error).__name__
            )

            raise PlanningError() from error


# Shared Planner Agent instance
planner_agent = PlannerAgent()