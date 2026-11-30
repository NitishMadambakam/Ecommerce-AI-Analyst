from datetime import date

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


# ==========================================
# ANALYTICS REQUEST
# ==========================================

class AnalyticsRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Natural language analytics question.",
        examples=[
            "What are the total orders?",
            "Show monthly revenue in 2025.",
            "Show top 5 categories by revenue."
        ]
    )

    reference_date: date | None = Field(
        default=None,
        description=(
            "Optional reference date for relative "
            "date calculations."
        )
    )

    max_sql_retries: int = Field(
        default=2,
        ge=0,
        le=3,
        strict=True,
        description=(
            "Maximum number of SQL correction attempts."
        )
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:

        value = value.strip()

        if not value:

            raise ValueError(
                "Question cannot be empty."
            )

        return value