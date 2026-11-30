from typing import Any, Literal

from pydantic import BaseModel, Field


# ==========================================
# RESPONSE STATUS
# ==========================================

AnalyticsStatus = Literal[
    "success",
    "clarification",
    "unsupported",
    "validation_failed",
    "execution_failed",
    "error"
]


ChartType = Literal[
    "none",
    "kpi",
    "table",
    "bar",
    "line",
    "pie",
    "scatter"
]


# ==========================================
# QUERY DATA
# ==========================================

class AnalyticsData(BaseModel):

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


# ==========================================
# CHART RECOMMENDATION
# ==========================================

class ChartRecommendation(BaseModel):

    chart_type: ChartType = "none"

    chart_title: str | None = None

    x_axis: str | None = None

    y_axis: str | None = None


# ==========================================
# PERFORMANCE
# ==========================================

class AnalyticsPerformance(BaseModel):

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
# TOKEN USAGE
# ==========================================

class AnalyticsUsage(BaseModel):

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
# API ERROR
# ==========================================

class AnalyticsError(BaseModel):

    error_code: str

    message: str

    stage: str | None = None

    retryable: bool = False


# ==========================================
# MAIN ANALYTICS RESPONSE
# ==========================================

class AnalyticsResponse(BaseModel):

    request_id: str

    question: str

    status: AnalyticsStatus

    message: str

    answer: str | None = None

    sql: str | None = None

    data: AnalyticsData | None = None

    chart: ChartRecommendation = Field(
        default_factory=ChartRecommendation
    )

    insights: list[str] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )

    limitations: list[str] = Field(
        default_factory=list
    )

    clarification_question: str | None = None

    performance: AnalyticsPerformance = Field(
        default_factory=AnalyticsPerformance
    )

    usage: AnalyticsUsage = Field(
        default_factory=AnalyticsUsage
    )

    error: AnalyticsError | None = None