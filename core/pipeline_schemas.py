from typing import Literal

from uuid import uuid4

from pydantic import (
    BaseModel,
    Field,
    model_validator
)

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult,
    SQLValidationResult,
    QueryExecutionResult,
    ExplanationResult
)


# ==========================================
# PIPELINE STATUS
# ==========================================

PipelineStatus = Literal[
    "success",
    "clarification",
    "unsupported",
    "validation_failed",
    "execution_failed",
    "error"
]


# ==========================================
# PIPELINE STAGE
# ==========================================

PipelineStage = Literal[
    "input",
    "planner",
    "sql_writer",
    "sql_validator",
    "sql_executor",
    "explainer",
    "completed"
]


# ==========================================
# PIPELINE ERROR
# ==========================================

class PipelineError(BaseModel):

    error_code: str = Field(min_length=1)

    message: str = Field(min_length=1)

    stage: PipelineStage

    retryable: bool = False


# ==========================================
# PERFORMANCE METRICS
# ==========================================

class PipelinePerformance(BaseModel):

    planning_seconds: float = Field(
        default=0,
        ge=0
    )

    sql_generation_seconds: float = Field(
        default=0,
        ge=0
    )

    sql_validation_seconds: float = Field(
        default=0,
        ge=0
    )

    sql_execution_seconds: float = Field(
        default=0,
        ge=0
    )

    explanation_seconds: float = Field(
        default=0,
        ge=0
    )

    total_seconds: float = Field(
        default=0,
        ge=0
    )


# ==========================================
# LLM USAGE
# ==========================================

class PipelineUsage(BaseModel):

    total_requests: int = Field(
        default=0,
        ge=0
    )

    successful_requests: int = Field(
        default=0,
        ge=0
    )

    failed_requests: int = Field(
        default=0,
        ge=0
    )

    input_tokens: int = Field(
        default=0,
        ge=0
    )

    output_tokens: int = Field(
        default=0,
        ge=0
    )

    total_tokens: int = Field(
        default=0,
        ge=0
    )


# ==========================================
# UNIFIED PIPELINE RESPONSE
# ==========================================

class PipelineResponse(BaseModel):

    request_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    question: str = Field(min_length=1)

    status: PipelineStatus

    current_stage: PipelineStage = "input"

    message: str = Field(min_length=1)

    # Agent outputs

    plan: QueryPlan | None = None

    generation_result: SQLGenerationResult | None = None

    validation_result: SQLValidationResult | None = None

    execution_result: QueryExecutionResult | None = None

    explanation: ExplanationResult | None = None

    # Clarification

    clarification_question: str | None = None

    # Errors and warnings

    error: PipelineError | None = None

    warnings: list[str] = Field(
        default_factory=list
    )

    # Performance and usage

    performance: PipelinePerformance = Field(
        default_factory=PipelinePerformance
    )

    usage: PipelineUsage = Field(
        default_factory=PipelineUsage
    )

    # ==========================================
    # RESPONSE CONSISTENCY VALIDATION
    # ==========================================

    @model_validator(mode="after")
    def validate_response(self):

        if not self.question.strip():

            raise ValueError(
                "Question cannot be blank."
            )

        if not self.message.strip():

            raise ValueError(
                "Message cannot be blank."
            )

        # Successful response

        if self.status == "success":

            if self.plan is None:

                raise ValueError(
                    "Successful response requires a query plan."
                )

            if self.plan.needs_clarification:

                raise ValueError(
                    "Successful response cannot require clarification."
                )

            if self.plan.intent == "unsupported":

                raise ValueError(
                    "Successful response cannot have unsupported intent."
                )

            if self.generation_result is None:

                raise ValueError(
                    "Successful response requires generated SQL."
                )

            if (
                self.validation_result is None
                or not self.validation_result.is_valid
            ):

                raise ValueError(
                    "Successful response requires valid SQL."
                )

            if (
                self.execution_result is None
                or not self.execution_result.success
            ):

                raise ValueError(
                    "Successful response requires successful execution."
                )

            if self.explanation is None:

                raise ValueError(
                    "Successful response requires an explanation."
                )

            if self.error is not None:

                raise ValueError(
                    "Successful response cannot contain an error."
                )

            if self.current_stage != "completed":

                raise ValueError(
                    "Successful response must have completed stage."
                )

        # Clarification response

        elif self.status == "clarification":

            if not (
                self.clarification_question
                and self.clarification_question.strip()
            ):

                raise ValueError(
                    "Clarification question is required."
                )

            if (
                self.plan is None
                or not self.plan.needs_clarification
            ):

                raise ValueError(
                    "A clarification response requires a clarification plan."
                )

        # Unsupported response

        elif self.status == "unsupported":

            if (
                self.plan is None
                or self.plan.intent != "unsupported"
            ):

                raise ValueError(
                    "Unsupported response requires unsupported intent."
                )

        # Validation failure

        elif self.status == "validation_failed":

            if (
                self.validation_result is None
                or self.validation_result.is_valid
            ):

                raise ValueError(
                    "Validation failure requires invalid SQL result."
                )

            if self.error is None:

                raise ValueError(
                    "Validation failure requires error details."
                )

        # Execution failure

        elif self.status == "execution_failed":

            if (
                self.execution_result is None
                or self.execution_result.success
            ):

                raise ValueError(
                    "Execution failure requires failed execution result."
                )

            if self.error is None:

                raise ValueError(
                    "Execution failure requires error details."
                )

        # Application error

        elif self.status == "error":

            if self.error is None:

                raise ValueError(
                    "Error response requires error details."
                )

        return self