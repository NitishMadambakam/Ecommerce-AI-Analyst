from datetime import date
from typing import TypedDict
from uuid import uuid4

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)

from core.pipeline_schemas import (
    PipelineStatus,
    PipelineStage,
    PipelineError,
    PipelinePerformance,
    PipelineUsage
)


# ==========================================
# LANGGRAPH WORKFLOW STATE
# ==========================================

class GraphState(TypedDict):

    # Request information

    request_id: str

    question: str

    reference_date: date | None

    # Workflow status

    status: PipelineStatus | None

    current_stage: PipelineStage

    message: str

    # Agent outputs

    plan: QueryPlan | None

    generation_result: SQLGenerationResult | None

    validation_result: SQLValidationResult | None

    execution_result: QueryExecutionResult | None

    explanation: ExplanationResult | None

    # Clarification

    clarification_question: str | None

    # Error handling

    error: PipelineError | None

    warnings: list[str]

    # SQL correction and retries

    sql_retry_count: int

    max_sql_retries: int

    validation_errors: list[str]

    previous_sql: str | None

    # Performance tracking

    performance: PipelinePerformance

    # LLM usage tracking

    usage: PipelineUsage

    usage_before: dict[str, int | float]

    # Workflow execution history

    visited_nodes: list[str]


# ==========================================
# INITIAL STATE FACTORY
# ==========================================

def create_initial_state(
    question: str,
    reference_date: date | None = None,
    max_sql_retries: int = 2
) -> GraphState:

    # Validate question

    if not isinstance(question, str):

        raise ValueError(
            "Question must be a string."
        )

    question = question.strip()

    if not question:

        raise ValueError(
            "Question cannot be empty."
        )

    if len(question) > 2000:

        raise ValueError(
            "Question cannot exceed 2000 characters."
        )

    # Validate reference date

    if (
        reference_date is not None
        and not isinstance(reference_date, date)
    ):

        raise ValueError(
            "Reference date must be a date object."
        )

    # Validate retry configuration

    if (
        type(max_sql_retries) is not int
        or max_sql_retries < 0
        or max_sql_retries > 3
    ):

        raise ValueError(
            "Maximum SQL retries must be an integer "
            "between 0 and 3."
        )

    # Create independent workflow state

    return GraphState(

        request_id=str(uuid4()),

        question=question,

        reference_date=reference_date,

        status=None,

        current_stage="input",

        message="Workflow initialized.",

        plan=None,

        generation_result=None,

        validation_result=None,

        execution_result=None,

        explanation=None,

        clarification_question=None,

        error=None,

        warnings=[],

        sql_retry_count=0,

        max_sql_retries=max_sql_retries,

        validation_errors=[],

        previous_sql=None,

        performance=PipelinePerformance(),

        usage=PipelineUsage(),

        usage_before={},

        visited_nodes=[]
    )