import json

from datetime import date
from unittest.mock import patch

import pytest

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)

from core.exceptions import (
    PlanningError,
    SQLGenerationError,
    ExplanationError,
    RateLimitExceededError,
    LLMTimeoutError,
    LLMAuthenticationError,
    LLMServiceUnavailableError
)

from workflow.sequential_pipeline import pipeline


QUESTION = "What are the total orders?"

REFERENCE_DATE = date(2026, 11, 28)

SQL = """
SELECT COUNT(DISTINCT order_id) AS total_orders
FROM orders
""".strip()


# ==========================================
# TEST FIXTURE
# ==========================================

@pytest.fixture
def mocked_agents():

    with (
        patch(
            "workflow.sequential_pipeline.planner_agent.plan"
        ) as planner,

        patch(
            "workflow.sequential_pipeline.sql_writer_agent.generate"
        ) as writer,

        patch(
            "workflow.sequential_pipeline.sql_validator_agent.validate"
        ) as validator,

        patch(
            "workflow.sequential_pipeline.sql_executor_agent.execute"
        ) as executor,

        patch(
            "workflow.sequential_pipeline.explainer_agent.explain"
        ) as explainer,

        patch(
            "workflow.sequential_pipeline.llm_service.get_usage_summary"
        ) as usage
    ):

        planner.return_value = QueryPlan(
            intent="aggregation",
            metrics=["total_orders"],
            required_tables=["orders"]
        )

        writer.return_value = SQLGenerationResult(
            sql=SQL,
            explanation="Count distinct orders.",
            tables_used=["orders"]
        )

        validator.return_value = SQLValidationResult(
            is_valid=True,
            validated_sql=SQL
        )

        executor.return_value = QueryExecutionResult(
            success=True,
            columns=["total_orders"],
            rows=[{"total_orders": 100000}],
            row_count=1,
            execution_time_seconds=0.05
        )

        explainer.return_value = ExplanationResult(
            answer="Total Orders is 100,000.",
            chart_type="kpi",
            chart_title="Total Orders",
            y_axis="total_orders"
        )

        usage.return_value = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0
        }

        yield {
            "planner": planner,
            "writer": writer,
            "validator": validator,
            "executor": executor,
            "explainer": explainer,
            "usage": usage
        }


# ==========================================
# 1. SUCCESSFUL PIPELINE
# ==========================================

def test_successful_pipeline(mocked_agents):

    response = pipeline.run(
        QUESTION,
        reference_date=REFERENCE_DATE
    )

    assert response.status == "success"

    assert response.current_stage == "completed"

    assert response.error is None

    assert response.execution_result.success

    assert response.execution_result.row_count == 1

    assert response.explanation.chart_type == "kpi"

    assert "100,000" in response.message


# ==========================================
# 2. ALL AGENTS EXECUTED
# ==========================================

def test_all_agents_called(mocked_agents):

    pipeline.run(QUESTION)

    for agent in [
        "planner",
        "writer",
        "validator",
        "executor",
        "explainer"
    ]:

        mocked_agents[agent].assert_called_once()


# ==========================================
# 3. AGENT EXECUTION ORDER
# ==========================================

def test_agent_execution_order(mocked_agents):

    execution_order = []

    expected_order = [
        "planner",
        "writer",
        "validator",
        "executor",
        "explainer"
    ]

    def create_side_effect(name, result):

        def execute(*args, **kwargs):

            execution_order.append(name)

            return result

        return execute

    for name in expected_order:

        agent = mocked_agents[name]

        agent.side_effect = create_side_effect(
            name,
            agent.return_value
        )

    response = pipeline.run(QUESTION)

    assert response.status == "success"

    assert execution_order == expected_order


# ==========================================
# 4. QUESTION FORWARDING
# ==========================================

def test_question_forwarding(mocked_agents):

    pipeline.run(
        QUESTION,
        reference_date=REFERENCE_DATE
    )

    mocked_agents["planner"].assert_called_once_with(
        question=QUESTION,
        reference_date=REFERENCE_DATE
    )

    mocked_agents["writer"].assert_called_once_with(
        question=QUESTION,
        plan=mocked_agents["planner"].return_value
    )


# ==========================================
# 5. AGENT OUTPUT FORWARDING
# ==========================================

def test_agent_output_forwarding(mocked_agents):

    pipeline.run(QUESTION)

    mocked_agents["validator"].assert_called_once_with(
        generation_result=mocked_agents["writer"].return_value,
        plan=mocked_agents["planner"].return_value
    )

    mocked_agents["executor"].assert_called_once_with(
        mocked_agents["validator"].return_value
    )

    mocked_agents["explainer"].assert_called_once_with(
        question=QUESTION,
        plan=mocked_agents["planner"].return_value,
        execution_result=mocked_agents["executor"].return_value
    )


# ==========================================
# 6. QUESTION NORMALIZATION
# ==========================================

def test_question_normalization(mocked_agents):

    response = pipeline.run(
        "   What are the total orders?   "
    )

    assert response.question == QUESTION

    assert response.status == "success"


# ==========================================
# 7. CLARIFICATION
# ==========================================

def test_clarification(mocked_agents):

    mocked_agents["planner"].return_value = QueryPlan(
        intent="ranking",
        needs_clarification=True,
        clarification_question=(
            "Best seller by revenue or orders?"
        )
    )

    response = pipeline.run(
        "Who is the best seller?"
    )

    assert response.status == "clarification"

    assert response.current_stage == "planner"

    assert response.clarification_question

    assert response.error is None

    mocked_agents["writer"].assert_not_called()

    mocked_agents["validator"].assert_not_called()

    mocked_agents["executor"].assert_not_called()

    mocked_agents["explainer"].assert_not_called()


# ==========================================
# 8. UNSUPPORTED QUESTION
# ==========================================

def test_unsupported_question(mocked_agents):

    mocked_agents["planner"].return_value = QueryPlan(
        intent="unsupported"
    )

    response = pipeline.run(
        "Delete all customers."
    )

    assert response.status == "unsupported"

    assert response.current_stage == "planner"

    assert response.error is None

    mocked_agents["writer"].assert_not_called()

    mocked_agents["validator"].assert_not_called()

    mocked_agents["executor"].assert_not_called()

    mocked_agents["explainer"].assert_not_called()


# ==========================================
# 9. SQL VALIDATION FAILURE
# ==========================================

def test_validation_failure(mocked_agents):

    mocked_agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=False,
            errors=["Unknown SQL column."]
        )
    )

    response = pipeline.run(QUESTION)

    assert response.status == "validation_failed"

    assert response.current_stage == "sql_validator"

    assert response.error.error_code == (
        "SQL_VALIDATION_ERROR"
    )

    assert response.execution_result is None

    mocked_agents["executor"].assert_not_called()

    mocked_agents["explainer"].assert_not_called()


# ==========================================
# 10. DATABASE EXECUTION FAILURES
# ==========================================

@pytest.mark.parametrize(
    "raw_error,expected_code,retryable",
    [
        (
            "QUERY_TIMEOUT: Query timed out.",
            "QUERY_TIMEOUT",
            False
        ),
        (
            "DATABASE_CONNECTION_ERROR: Connection lost.",
            "DATABASE_CONNECTION_ERROR",
            True
        ),
        (
            "QUERY_EXECUTION_ERROR: Database error.",
            "QUERY_EXECUTION_ERROR",
            False
        ),
        (
            "SQL_VALIDATION_ERROR: Unsafe SQL.",
            "SQL_VALIDATION_ERROR",
            False
        ),
        (
            "Unexpected database error.",
            "QUERY_EXECUTION_ERROR",
            False
        )
    ]
)
def test_execution_failure(
    mocked_agents,
    raw_error,
    expected_code,
    retryable
):

    mocked_agents["executor"].return_value = (
        QueryExecutionResult(
            success=False,
            columns=[],
            rows=[],
            row_count=0,
            execution_time_seconds=0.01,
            error=raw_error
        )
    )

    response = pipeline.run(QUESTION)

    assert response.status == "execution_failed"

    assert response.current_stage == "sql_executor"

    assert response.error.error_code == expected_code

    assert response.error.retryable == retryable

    assert response.explanation is None

    mocked_agents["explainer"].assert_not_called()


# ==========================================
# 11. PLANNER APPLICATION ERRORS
# ==========================================

@pytest.mark.parametrize(
    "error",
    [
        PlanningError(),
        RateLimitExceededError(),
        LLMTimeoutError(),
        LLMAuthenticationError(),
        LLMServiceUnavailableError()
    ]
)
def test_planner_errors(mocked_agents, error):

    mocked_agents["planner"].side_effect = error

    response = pipeline.run(QUESTION)

    assert response.status == "error"

    assert response.current_stage == "planner"

    assert response.error.error_code == error.error_code

    assert response.error.retryable == error.retryable

    mocked_agents["writer"].assert_not_called()

    mocked_agents["validator"].assert_not_called()

    mocked_agents["executor"].assert_not_called()

    mocked_agents["explainer"].assert_not_called()


# ==========================================
# 12. SQL WRITER ERROR
# ==========================================

def test_sql_writer_error(mocked_agents):

    mocked_agents["writer"].side_effect = (
        SQLGenerationError()
    )

    response = pipeline.run(QUESTION)

    assert response.status == "error"

    assert response.current_stage == "sql_writer"

    assert response.error.error_code == (
        "SQL_GENERATION_ERROR"
    )

    assert response.plan is not None

    mocked_agents["validator"].assert_not_called()

    mocked_agents["executor"].assert_not_called()

    mocked_agents["explainer"].assert_not_called()


# ==========================================
# 13. EXPLAINER ERROR
# ==========================================

def test_explainer_error(mocked_agents):

    mocked_agents["explainer"].side_effect = (
        ExplanationError()
    )

    response = pipeline.run(QUESTION)

    assert response.status == "error"

    assert response.current_stage == "explainer"

    assert response.execution_result.success

    assert response.execution_result.row_count == 1

    assert response.explanation is None


# ==========================================
# 14. UNEXPECTED ERRORS
# ==========================================

@pytest.mark.parametrize(
    "agent,expected_stage",
    [
        ("planner", "planner"),
        ("writer", "sql_writer"),
        ("validator", "sql_validator"),
        ("executor", "sql_executor"),
        ("explainer", "explainer")
    ]
)
def test_unexpected_errors(
    mocked_agents,
    agent,
    expected_stage
):

    mocked_agents[agent].side_effect = RuntimeError(
        "Internal secret error details."
    )

    response = pipeline.run(QUESTION)

    assert response.status == "error"

    assert response.current_stage == expected_stage

    assert response.error.error_code == "APPLICATION_ERROR"

    assert "secret" not in response.message

    assert "secret" not in response.error.message


# ==========================================
# 15. EMPTY DATABASE RESULTS
# ==========================================

def test_empty_results(mocked_agents):

    mocked_agents["executor"].return_value = (
        QueryExecutionResult(
            success=True,
            columns=["product_name"],
            rows=[],
            row_count=0,
            execution_time_seconds=0.01
        )
    )

    mocked_agents["explainer"].return_value = (
        ExplanationResult(
            answer="No matching records were found.",
            chart_type="none"
        )
    )

    response = pipeline.run(QUESTION)

    assert response.status == "success"

    assert response.execution_result.row_count == 0

    assert response.explanation.chart_type == "none"


# ==========================================
# 16. WARNING PROPAGATION
# ==========================================

def test_warning_propagation(mocked_agents):

    mocked_agents["validator"].return_value = (
        SQLValidationResult(
            is_valid=True,
            validated_sql=SQL,
            warnings=[
                "Full table scan detected."
            ]
        )
    )

    response = pipeline.run(QUESTION)

    assert response.status == "success"

    assert "Full table scan detected." in response.warnings


# ==========================================
# 17. PERFORMANCE TRACKING
# ==========================================

def test_performance_tracking(mocked_agents):

    response = pipeline.run(QUESTION)

    performance = response.performance

    assert performance.planning_seconds >= 0

    assert performance.sql_generation_seconds >= 0

    assert performance.sql_validation_seconds >= 0

    assert performance.sql_execution_seconds >= 0

    assert performance.explanation_seconds >= 0

    assert performance.total_seconds >= 0

    stage_total = (
        performance.planning_seconds
        + performance.sql_generation_seconds
        + performance.sql_validation_seconds
        + performance.sql_execution_seconds
        + performance.explanation_seconds
    )

    assert performance.total_seconds + 0.001 >= stage_total


# ==========================================
# 18. EARLY TERMINATION PERFORMANCE
# ==========================================

def test_early_termination_performance(mocked_agents):

    mocked_agents["planner"].return_value = QueryPlan(
        intent="unsupported"
    )

    response = pipeline.run(QUESTION)

    assert response.performance.sql_generation_seconds == 0

    assert response.performance.sql_validation_seconds == 0

    assert response.performance.sql_execution_seconds == 0

    assert response.performance.explanation_seconds == 0


# ==========================================
# 19. LLM USAGE TRACKING
# ==========================================

def test_usage_tracking(mocked_agents):

    mocked_agents["usage"].side_effect = [

        {
            "total_requests": 10,
            "successful_requests": 9,
            "failed_requests": 1,
            "input_tokens": 10000,
            "output_tokens": 1000,
            "total_tokens": 11000
        },

        {
            "total_requests": 13,
            "successful_requests": 11,
            "failed_requests": 2,
            "input_tokens": 14000,
            "output_tokens": 1500,
            "total_tokens": 15500
        }
    ]

    response = pipeline.run(QUESTION)

    assert response.usage.total_requests == 3

    assert response.usage.successful_requests == 2

    assert response.usage.failed_requests == 1

    assert response.usage.input_tokens == 4000

    assert response.usage.output_tokens == 500

    assert response.usage.total_tokens == 4500


# ==========================================
# 20. COUNTER RESET PROTECTION
# ==========================================

def test_usage_counter_reset(mocked_agents):

    mocked_agents["usage"].side_effect = [

        {
            "total_requests": 10,
            "total_tokens": 5000
        },

        {
            "total_requests": 0,
            "total_tokens": 0
        }
    ]

    response = pipeline.run(QUESTION)

    assert response.usage.total_requests == 0

    assert response.usage.total_tokens == 0


# ==========================================
# 21. UNIQUE REQUEST ID
# ==========================================

def test_unique_request_ids(mocked_agents):

    first = pipeline.run(QUESTION)

    second = pipeline.run(QUESTION)

    assert first.request_id != second.request_id


# ==========================================
# 22. REQUEST ISOLATION
# ==========================================

def test_request_isolation(mocked_agents):

    first = pipeline.run(QUESTION)

    mocked_agents["planner"].return_value = QueryPlan(
        intent="unsupported"
    )

    second = pipeline.run("Delete all orders.")

    assert first.status == "success"

    assert second.status == "unsupported"

    assert second.generation_result is None

    assert second.validation_result is None

    assert second.execution_result is None

    assert second.explanation is None


# ==========================================
# 23. JSON SERIALIZATION
# ==========================================

def test_json_serialization(mocked_agents):

    response = pipeline.run(QUESTION)

    serialized = response.model_dump_json()

    restored = json.loads(serialized)

    assert restored["status"] == "success"

    assert restored["execution_result"]["row_count"] == 1

    assert restored["explanation"]["chart_type"] == "kpi"


# ==========================================
# 24. INVALID INPUT
# ==========================================

@pytest.mark.parametrize(
    "question",
    [
        None,
        100,
        "",
        "   ",
        "a" * 2001
    ]
)
def test_invalid_input(mocked_agents, question):

    response = pipeline.run(question)

    assert response.status == "error"

    assert response.current_stage == "input"

    assert response.error.error_code == "INVALID_INPUT"

    mocked_agents["planner"].assert_not_called()

    mocked_agents["writer"].assert_not_called()

    mocked_agents["validator"].assert_not_called()

    mocked_agents["executor"].assert_not_called()

    mocked_agents["explainer"].assert_not_called()

    mocked_agents["usage"].assert_not_called()