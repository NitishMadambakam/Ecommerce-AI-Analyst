import logging

from langsmith import traceable

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)

from core.context_builder import context_builder
from core.plan_validator import plan_validator
from core.llm_service import llm_service
from core.retry_handler import retry_handler
from core.sql_response_validator import sql_response_validator
from core.sql_correction_policy import sql_correction_policy
from core.sql_security_validator import sql_security_validator

from core.exceptions import (
    EcommerceAIError,
    SQLGenerationError
)

from prompts.sql_correction_prompt import (
    build_sql_correction_prompt
)


logger = logging.getLogger(__name__)


class SQLCorrectionAgent:

    # ==========================================
    # 1. INPUT VALIDATION
    # ==========================================

    def validate_input(
        self,
        question,
        plan,
        previous_sql,
        validation_errors,
        retry_count,
        max_retries
    ):

        if not isinstance(question, str):

            raise SQLGenerationError(
                "Question must be a string."
            )

        if not question.strip():

            raise SQLGenerationError(
                "Question cannot be empty."
            )

        if len(question.strip()) > 2000:

            raise SQLGenerationError(
                "Question exceeds maximum length."
            )

        if not isinstance(plan, QueryPlan):

            raise SQLGenerationError(
                "Invalid query plan."
            )

        if plan.intent == "unsupported":

            raise SQLGenerationError(
                "Unsupported query plan."
            )

        if plan.needs_clarification:

            raise SQLGenerationError(
                "Query plan requires clarification."
            )

        if not isinstance(previous_sql, str):

            raise SQLGenerationError(
                "Previous SQL must be a string."
            )

        if not previous_sql.strip():

            raise SQLGenerationError(
                "Previous SQL cannot be empty."
            )

        if len(previous_sql) > 20000:

            raise SQLGenerationError(
                "Previous SQL exceeds maximum length."
            )

        if not sql_correction_policy.can_retry(
            validation_errors=validation_errors,
            retry_count=retry_count,
            max_retries=max_retries
        ):

            raise SQLGenerationError(
                "SQL correction is not permitted."
            )

        return question.strip()

    # ==========================================
    # 2. SQL CORRECTION
    # ==========================================

    @traceable(
        name="SQL Correction Agent",
        run_type="chain"
    )
    def correct(
        self,
        question: str,
        plan: QueryPlan,
        previous_sql: str,
        validation_errors: list[str],
        retry_count: int,
        max_retries: int
    ) -> SQLGenerationResult:

        try:

            # 1. Validate inputs

            question = self.validate_input(
                question=question,
                plan=plan,
                previous_sql=previous_sql,
                validation_errors=validation_errors,
                retry_count=retry_count,
                max_retries=max_retries
            )

            # 2. Recheck previous SQL security

            sql_security_validator.validate(previous_sql)

            # 3. Validate the original query plan

            plan = plan_validator.validate(plan)

            # 4. Build relevant SQL context

            context = context_builder.build_sql_context(
                table_names=plan.required_tables,
                metric_keys=plan.metrics
            )

            # 5. Build correction prompt

            prompt = build_sql_correction_prompt(
                question=question,
                query_plan=plan,
                context=context,
                previous_sql=previous_sql,
                validation_errors=validation_errors,
                retry_count=retry_count + 1,
                max_retries=max_retries
            )

            # 6. Generate corrected SQL

            result = retry_handler.execute(
                llm_service.invoke_structured,
                prompt=prompt,
                schema=SQLGenerationResult
            )

            # 7. Validate response type

            if not isinstance(
                result,
                SQLGenerationResult
            ):

                raise SQLGenerationError(
                    "Invalid SQL correction response."
                )

            # 8. Validate SQL response

            result = sql_response_validator.validate(
                result,
                context["required_tables"]
            )

            # 9. Reject unchanged SQL

            if (
                result.sql.strip().rstrip(";")
                == previous_sql.strip().rstrip(";")
            ):

                raise SQLGenerationError(
                    "SQL correction returned unchanged SQL."
                )

            # 10. Log successful correction

            logger.info(
                "SQL correction attempt %s of %s completed.",
                retry_count + 1,
                max_retries
            )

            return result

        except EcommerceAIError:

            raise

        except Exception as error:

            logger.warning(
                "SQL correction failed: %s",
                type(error).__name__
            )

            raise SQLGenerationError(
                "Failed to correct SQL."
            ) from error


# Shared agent instance

sql_correction_agent = SQLCorrectionAgent()