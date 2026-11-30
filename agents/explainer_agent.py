import logging

from decimal import Decimal
from time import perf_counter

from langsmith import traceable

from core.agent_schemas import (
    QueryPlan,
    QueryExecutionResult,
    ExplanationResult
)

from core.result_context_builder import (
    result_context_builder
)

from core.explanation_validator import (
    explanation_validator
)

from core.business_registry import business_registry

from core.llm_service import llm_service

from core.retry_handler import retry_handler

from core.exceptions import (
    EcommerceAIError,
    ExplanationError
)

from prompts.explainer_prompt import (
    build_explainer_prompt
)


logger = logging.getLogger(__name__)


class ExplainerAgent:

    MONETARY_METRICS = {
        "gross_revenue",
        "revenue",
        "net_revenue",
        "total_discount",
        "total_refunds",
        "cost_of_goods_sold",
        "gross_profit",
        "average_order_value"
    }

    PERCENTAGE_METRICS = {
        "profit_margin",
        "cancellation_rate",
        "return_rate"
    }

    # ==========================================
    # INPUT VALIDATION
    # ==========================================

    def validate_input(
        self,
        question,
        plan,
        execution_result
    ):

        if not isinstance(question, str):

            raise ExplanationError(
                "Question must be a string."
            )

        if not question.strip():

            raise ExplanationError(
                "Question cannot be empty."
            )

        if len(question) > 2000:

            raise ExplanationError(
                "Question exceeds maximum length."
            )

        if not isinstance(plan, QueryPlan):

            raise ExplanationError(
                "Invalid query plan."
            )

        if not isinstance(
            execution_result,
            QueryExecutionResult
        ):

            raise ExplanationError(
                "Invalid execution result."
            )

        if plan.needs_clarification:

            raise ExplanationError(
                "Query plan requires clarification."
            )

        if plan.intent == "unsupported":

            raise ExplanationError(
                "Cannot explain an unsupported query."
            )

    # ==========================================
    # METRIC DISPLAY NAME
    # ==========================================

    def get_metric_name(self, metric_key):

        if business_registry.metric_exists(
            metric_key
        ):

            metric = business_registry.get_metric(
                metric_key
            )

            return metric["name"]

        return metric_key.replace(
            "_", " "
        ).title()

    # ==========================================
    # FORMAT NUMERIC VALUES
    # ==========================================

    def format_numeric_value(
        self,
        value,
        metric_key=None
    ):

        number = Decimal(str(value))

        if metric_key in self.MONETARY_METRICS:

            return f"₹{number:,.2f}"

        if metric_key in self.PERCENTAGE_METRICS:

            return f"{number:,.2f}%"

        if number == number.to_integral_value():

            return f"{number:,.0f}"

        return f"{number:,f}"

    # ==========================================
    # FAILED EXECUTION
    # ==========================================

    def explain_failure(self):

        return ExplanationResult(
            answer=(
                "The database query could not be "
                "completed. Please try again or "
                "refine your question."
            ),
            insights=[],
            chart_type="none",
            chart_title=None,
            x_axis=None,
            y_axis=None,
            limitations=[
                "No database results were available."
            ]
        )

    # ==========================================
    # EMPTY RESULTS
    # ==========================================

    def explain_empty(self):

        return ExplanationResult(
            answer=(
                "No matching records were found "
                "for your question."
            ),
            insights=[],
            chart_type="none",
            chart_title=None,
            x_axis=None,
            y_axis=None,
            limitations=[
                "The query returned no matching records."
            ]
        )

    # ==========================================
    # SINGLE KPI DETECTION
    # ==========================================

    def is_single_kpi(
        self,
        plan,
        execution_result
    ):

        return (
            plan.intent == "aggregation"
            and len(plan.metrics) == 1
            and not plan.dimensions
            and execution_result.row_count == 1
            and len(execution_result.columns) == 1
        )

    # ==========================================
    # SINGLE KPI EXPLANATION
    # ==========================================

    def explain_single_kpi(
        self,
        plan,
        execution_result
    ):

        column = execution_result.columns[0]

        value = execution_result.rows[0].get(
            column
        )

        metric_key = plan.metrics[0]

        metric_name = self.get_metric_name(
            metric_key
        )

        if value is None:

            return ExplanationResult(
                answer=(
                    f"No value is available for "
                    f"{metric_name} under the "
                    "requested conditions."
                ),
                chart_type="none",
                limitations=[
                    "The database returned a NULL value."
                ]
            )

        if not result_context_builder.is_numeric(
            value
        ):

            return self.explain_table(
                execution_result
            )

        formatted_value = (
            self.format_numeric_value(
                value,
                metric_key
            )
        )

        return ExplanationResult(
            answer=(
                f"{metric_name} is "
                f"{formatted_value} for the "
                "requested conditions."
            ),
            insights=[],
            chart_type="kpi",
            chart_title=metric_name,
            x_axis=None,
            y_axis=column,
            limitations=[]
        )

    # ==========================================
    # TABLE EXPLANATION
    # ==========================================

    def explain_table(
        self,
        execution_result
    ):

        return ExplanationResult(
            answer=(
                f"The query returned "
                f"{execution_result.row_count:,} "
                "result rows. Review the table "
                "for the requested details."
            ),
            insights=[],
            chart_type="table",
            chart_title="Query Results",
            x_axis=None,
            y_axis=None,
            limitations=[]
        )

    # ==========================================
    # LLM EXPLANATION
    # ==========================================

    def generate_llm_explanation(
        self,
        context
    ):

        formatted_context = (
            result_context_builder.format_context(
                context
            )
        )

        prompt = build_explainer_prompt(
            formatted_context
        )

        result = retry_handler.execute(
            llm_service.invoke_structured,
            prompt=prompt,
            schema=ExplanationResult
        )

        if not isinstance(
            result,
            ExplanationResult
        ):

            raise ExplanationError(
                "Invalid LLM explanation response."
            )

        return result

    # ==========================================
    # FALLBACK EXPLANATION
    # ==========================================

    def generate_fallback(
        self,
        execution_result
    ):

        result = self.explain_table(
            execution_result
        )

        result.limitations.append(
            "AI-generated insights are temporarily "
            "unavailable. Database results remain "
            "available for review."
        )

        return result

    # ==========================================
    # MAIN EXPLAINER AGENT
    # ==========================================

    @traceable(
        name="Explainer Agent",
        run_type="chain"
    )
    def explain(
        self,
        question: str,
        plan: QueryPlan,
        execution_result: QueryExecutionResult
    ) -> ExplanationResult:

        start_time = perf_counter()

        self.validate_input(
            question,
            plan,
            execution_result
        )

        # 1. Failed database execution

        if not execution_result.success:

            return self.explain_failure()

        # 2. Empty results

        if execution_result.row_count == 0:

            return self.explain_empty()

        # 3. Prepare result context

        try:

            context = (
                result_context_builder.build_context(
                    question=question,
                    plan=plan,
                    execution_result=execution_result
                )
            )

            # 4. Select explanation strategy

            if self.is_single_kpi(
                plan,
                execution_result
            ):

                strategy = "deterministic_kpi"

                result = self.explain_single_kpi(
                    plan,
                    execution_result
                )

            elif plan.intent == "detail":

                strategy = "deterministic_table"

                result = self.explain_table(
                    execution_result
                )

            elif context["result"]["excluded_columns"]:

                strategy = "deterministic_privacy"

                result = self.explain_table(
                    execution_result
                )

            else:

                strategy = "llm"

                try:

                    result = (
                        self.generate_llm_explanation(
                            context
                        )
                    )

                except EcommerceAIError as error:

                    strategy = "fallback"

                    logger.warning(
                        "LLM explanation unavailable | "
                        "Error: %s",
                        error.error_code
                    )

                    result = self.generate_fallback(
                        execution_result
                    )

            # 5. Validate final explanation

            result = explanation_validator.validate(
                result,
                context
            )

            elapsed = perf_counter() - start_time

            logger.info(
                "Explanation completed | "
                "Strategy: %s | "
                "Chart: %s | "
                "Latency: %.3f seconds",
                strategy,
                result.chart_type,
                elapsed
            )

            return result

        except EcommerceAIError:

            raise

        except Exception as error:

            logger.error(
                "Explanation failed | Error: %s",
                type(error).__name__
            )

            raise ExplanationError(
                "Unable to generate explanation."
            ) from error


# Shared Explainer Agent instance

explainer_agent = ExplainerAgent()