import logging

from time import perf_counter

from langsmith import traceable

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult
)

from core.plan_validator import plan_validator

from core.context_builder import context_builder

from core.sql_security_validator import (
    sql_security_validator
)

from core.sql_schema_validator import (
    sql_schema_validator
)

from core.sql_join_validator import (
    sql_join_validator
)

from core.sql_performance_validator import (
    sql_performance_validator
)

from core.sql_explain_validator import (
    sql_explain_validator
)

from core.exceptions import (
    EcommerceAIError,
    SQLValidationError
)

from core.sql_privacy_validator import (
    sql_privacy_validator
)

logger = logging.getLogger(__name__)


class SQLValidatorAgent:

    # ==========================================
    # INPUT VALIDATION
    # ==========================================

    def validate_input(
        self,
        generation_result,
        plan
    ):

        if not isinstance(
            generation_result,
            SQLGenerationResult
        ):

            raise SQLValidationError(
                "Invalid SQL generation result."
            )

        if not isinstance(plan, QueryPlan):

            raise SQLValidationError(
                "Invalid query plan."
            )

        if plan.needs_clarification:

            raise SQLValidationError(
                "Query plan requires clarification."
            )

        if plan.intent == "unsupported":

            raise SQLValidationError(
                "Unsupported query intent."
            )

    # ==========================================
    # VALIDATOR AGENT
    # ==========================================

    @traceable(
        name="SQL Validator Agent",
        run_type="chain"
    )
    def validate(
        self,
        generation_result: SQLGenerationResult,
        plan: QueryPlan
    ) -> SQLValidationResult:

        start_time = perf_counter()

        warnings = []

        current_stage = "Input Validation"

        try:

            # 1. Validate input

            self.validate_input(
                generation_result,
                plan
            )

            # 2. Validate query plan

            current_stage = "Plan Validation"

            validated_plan = plan_validator.validate(
                plan
            )

            # 3. Build allowed schema context

            current_stage = "Context Validation"

            context = context_builder.build_sql_context(
                table_names=validated_plan.required_tables,
                metric_keys=validated_plan.metrics
            )

            allowed_tables = context["required_tables"]

            original_sql = generation_result.sql

            # ==================================
            # LAYER 1: SECURITY VALIDATION
            # ==================================

            current_stage = "Security Validation"

            query = sql_security_validator.validate(
                original_sql
            )

            # ==========================================
            # PRIVACY VALIDATION
            # ==========================================

            privacy_errors = sql_privacy_validator.validate(
                generation_result.sql
            )

            if privacy_errors:

                return SQLValidationResult(
                    is_valid=False,
                    validated_sql=None,
                    errors=privacy_errors,
                    warnings=[]
                )



            # ==================================
            # LAYER 2: SCHEMA VALIDATION
            # ==================================

            current_stage = "Schema Validation"

            query = sql_schema_validator.validate(
                query,
                allowed_tables
            )

            # ==================================
            # LAYER 3: JOIN VALIDATION
            # ==================================

            current_stage = "JOIN Validation"

            query = sql_join_validator.validate(
                query
            )

            # ==================================
            # LAYER 4: PERFORMANCE VALIDATION
            # ==================================

            current_stage = "Performance Validation"

            validated_sql = (
                sql_performance_validator.validate(
                    query
                )
            )

            # Recheck the final rewritten SQL.

            current_stage = "Final Security Validation"

            final_query = sql_security_validator.validate(
                validated_sql
            )

            sql_schema_validator.validate(
                final_query,
                allowed_tables
            )

            sql_join_validator.validate(
                final_query
            )

            # ==================================
            # LAYER 5: MYSQL EXPLAIN
            # ==================================

            current_stage = "EXPLAIN Validation"

            explain_result = (
                sql_explain_validator.validate(
                    validated_sql
                )
            )

            if not explain_result["is_valid"]:

                raise SQLValidationError(
                    "MySQL EXPLAIN validation failed."
                )

            warnings.extend(
                explain_result["warnings"]
            )

            # ==================================
            # SUCCESSFUL VALIDATION
            # ==================================

            elapsed = perf_counter() - start_time

            logger.info(
                "SQL Validator completed | "
                "Status: Valid | "
                "Warnings: %s | "
                "Latency: %.3f seconds",
                len(warnings),
                elapsed
            )

            return SQLValidationResult(
                is_valid=True,
                validated_sql=validated_sql,
                errors=[],
                warnings=warnings
            )

        # ======================================
        # EXPECTED VALIDATION ERRORS
        # ======================================

        except EcommerceAIError as error:

            logger.warning(
                "SQL validation failed | "
                "Stage: %s | Error: %s",
                current_stage,
                error.error_code
            )

            return SQLValidationResult(
                is_valid=False,
                validated_sql=None,
                errors=[
                    f"{current_stage}: {str(error)}"
                ],
                warnings=warnings
            )

        # ======================================
        # UNEXPECTED ERRORS
        # ======================================

        except Exception as error:

            logger.error(
                "Unexpected validation failure | "
                "Stage: %s | Error: %s",
                current_stage,
                type(error).__name__
            )

            return SQLValidationResult(
                is_valid=False,
                validated_sql=None,
                errors=[
                    f"{current_stage}: "
                    "Unexpected validation error."
                ],
                warnings=warnings
            )


# Shared validator agent instance

sql_validator_agent = SQLValidatorAgent()