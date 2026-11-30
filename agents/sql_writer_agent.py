import logging

from time import perf_counter

from langsmith import traceable

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)

from core.sql_response_validator import (
    sql_response_validator
)

from core.context_builder import context_builder
from core.plan_validator import plan_validator
from core.llm_service import llm_service
from core.retry_handler import retry_handler

from core.exceptions import (
    EcommerceAIError,
    SQLGenerationError
)

from prompts.sql_writer_prompt import (
    build_sql_writer_prompt
)


logger = logging.getLogger(__name__)


class SQLWriterAgent:

    # ==========================================
    # VALIDATE INPUT
    # ==========================================

    def _validate_input(
        self,
        question: str,
        plan: QueryPlan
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

        if not isinstance(plan, QueryPlan):

            raise SQLGenerationError(
                "Invalid query plan."
            )

        if plan.needs_clarification:

            raise SQLGenerationError(
                "Query plan requires clarification."
            )

        if plan.intent == "unsupported":

            raise SQLGenerationError(
                "Unsupported query plan."
            )

    # ==========================================
    # GENERATE SQL
    # ==========================================

    @traceable(
        name="SQL Writer Agent",
        run_type="chain"
    )
    def generate(
        self,
        question: str,
        plan: QueryPlan
    ) -> SQLGenerationResult:

        self._validate_input(
            question,
            plan
        )

        question = question.strip()

        start_time = perf_counter()

        try:

            # 1. Validate and normalize query plan

            validated_plan = (
                plan_validator.validate(plan)
            )

            # 2. Build relevant schema and metric context

            context = context_builder.build_sql_context(
                table_names=validated_plan.required_tables,
                metric_keys=validated_plan.metrics
            )

            # 3. Format context

            formatted_context = (
                context_builder.format_context(
                    context
                )
            )

            # 4. Serialize query plan

            serialized_plan = (
                validated_plan.model_dump_json(
                    indent=2
                )
            )

            # 5. Build SQL Writer prompt

            prompt = build_sql_writer_prompt(
                question=question,
                query_plan=serialized_plan,
                context=formatted_context
            )

            # 6. Generate SQL using Gemini

            result = retry_handler.execute(
                llm_service.invoke_structured,
                prompt=prompt,
                schema=SQLGenerationResult
            )


            # 7. Validate SQL generation response

            result = sql_response_validator.validate(
                result=result,
                allowed_tables=context["required_tables"]
            )

            # 8. Calculate execution time

            elapsed = (
                perf_counter() - start_time
            )

            logger.info(
                "SQL Writer completed | "
                "Intent: %s | "
                "Context Tables: %s | "
                "Latency: %.2f seconds",
                validated_plan.intent,
                len(context["required_tables"]),
                elapsed
            )

            # 9. Return generated SQL result

            return result

        except EcommerceAIError:

            raise

        except Exception as error:

            logger.error(
                "SQL Writer failed: %s",
                type(error).__name__
            )

            raise SQLGenerationError() from error


# Shared SQL Writer Agent instance

sql_writer_agent = SQLWriterAgent()