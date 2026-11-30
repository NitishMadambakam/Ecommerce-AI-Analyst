from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


# ==========================================
# PLANNER AGENT OUTPUT
# ==========================================

class QueryPlan(BaseModel):

    intent: Literal[
        "aggregation",
        "comparison",
        "trend",
        "ranking",
        "detail",
        "unsupported"
    ]

    metrics: list[str] = Field(
        default_factory=list
    )

    required_tables: list[str] = Field(
        default_factory=list
    )

    dimensions: list[str] = Field(
        default_factory=list
    )

    filters: list[str] = Field(
        default_factory=list
    )

    start_date: date | None = None

    end_date: date | None = None

    limit: int | None = Field(
        default=None,
        ge=1
    )

    sort_order: Literal["ASC", "DESC"] | None = None

    needs_clarification: bool = False

    clarification_question: str | None = None

    @model_validator(mode="after")
    def validate_plan(self):

        if self.start_date and self.end_date:

            if self.end_date <= self.start_date:

                raise ValueError(
                    "End date must be after start date."
                )

        if self.needs_clarification:

            if not self.clarification_question:

                raise ValueError(
                    "Clarification question is required."
                )

        return self


# ==========================================
# SQL WRITER AGENT OUTPUT
# ==========================================

class SQLGenerationResult(BaseModel):

    sql: str = Field(
        min_length=1,
        description="Generated MySQL SELECT query"
    )

    explanation: str

    tables_used: list[str] = Field(
        default_factory=list
    )

    assumptions: list[str] = Field(
        default_factory=list
    )


# ==========================================
# VALIDATOR AGENT OUTPUT
# ==========================================

class SQLValidationResult(BaseModel):

    is_valid: bool

    validated_sql: str | None = None

    errors: list[str] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_result(self):

        if self.is_valid and not self.validated_sql:

            raise ValueError(
                "Valid SQL must be provided."
            )

        if not self.is_valid and not self.errors:

            raise ValueError(
                "Invalid SQL must contain errors."
            )

        return self


# ==========================================
# EXECUTOR AGENT OUTPUT
# ==========================================

class QueryExecutionResult(BaseModel):

    success: bool

    columns: list[str] = Field(
        default_factory=list
    )

    rows: list[dict[str, Any]] = Field(
        default_factory=list
    )

    row_count: int = Field(
        default=0,
        ge=0
    )

    execution_time_seconds: float = Field(
        default=0,
        ge=0
    )

    error: str | None = None

    @model_validator(mode="after")
    def validate_result(self):

        if self.success:

            if self.row_count != len(self.rows):

                raise ValueError(
                    "Row count does not match returned rows."
                )

        elif not self.error:

            raise ValueError(
                "Failed execution must contain an error."
            )

        return self


# ==========================================
# EXPLAINER AGENT OUTPUT
# ==========================================

class ExplanationResult(BaseModel):

    answer: str = Field(min_length=1)

    insights: list[str] = Field(
        default_factory=list
    )

    chart_type: Literal[
        "none",
        "bar",
        "line",
        "pie",
        "scatter",
        "table",
        "kpi"
    ] = "none"

    chart_title: str | None = None

    x_axis: str | None = None

    y_axis: str | None = None

    limitations: list[str] = Field(
        default_factory=list
    )