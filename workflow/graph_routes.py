from typing import Literal

from langgraph.graph import END

from workflow.graph_state import GraphState
from core.sql_correction_policy import sql_correction_policy


# ==========================================
# 1. ROUTE AFTER PLANNER
# ==========================================

def route_after_planner(
    state: GraphState
) -> Literal["sql_writer", "__end__"]:

    if state["status"] is not None:

        return END

    plan = state["plan"]

    if plan is None:

        return END

    if plan.intent == "unsupported":

        return END

    if plan.needs_clarification:

        return END

    return "sql_writer"


# ==========================================
# 2. ROUTE AFTER SQL WRITER
# ==========================================

def route_after_sql_writer(
    state: GraphState
) -> Literal["sql_validator", "__end__"]:

    if state["status"] is not None:

        return END

    generation_result = state["generation_result"]

    if generation_result is None:

        return END

    if not generation_result.sql.strip():

        return END

    return "sql_validator"


# ==========================================
# 3. ROUTE AFTER SQL VALIDATOR
# ==========================================

def route_after_sql_validator(
    state: GraphState
) -> Literal[
    "sql_executor",
    "sql_correction",
    "__end__"
]:

    status = state["status"]

    # Stop on application errors.

    if status not in (
        None,
        "validation_failed"
    ):

        return END

    validation_result = state["validation_result"]

    if validation_result is None:

        return END

    # SQL passed validation.

    if validation_result.is_valid:

        if (
            status is None
            and validation_result.validated_sql
            and validation_result.validated_sql.strip()
            and not validation_result.errors
        ):

            return "sql_executor"

        return END

    # SQL failed validation.

    if status != "validation_failed":

        return END

    # Check correction eligibility.

    can_retry = sql_correction_policy.can_retry(
        validation_errors=validation_result.errors,
        retry_count=state["sql_retry_count"],
        max_retries=state["max_sql_retries"]
    )

    if can_retry:

        return "sql_correction"

    # Correction is not permitted or retry limit reached.

    return END


# ==========================================
# 4. ROUTE AFTER SQL CORRECTION
# ==========================================

def route_after_sql_correction(
    state: GraphState
) -> Literal["sql_validator", "__end__"]:

    if state["status"] is not None:

        return END

    generation_result = state["generation_result"]

    if generation_result is None:

        return END

    if not generation_result.sql.strip():

        return END

    return "sql_validator"


# ==========================================
# 5. ROUTE AFTER SQL EXECUTOR
# ==========================================

def route_after_sql_executor(
    state: GraphState
) -> Literal["explainer", "__end__"]:

    if state["status"] is not None:

        return END

    execution_result = state["execution_result"]

    if execution_result is None:

        return END

    if not execution_result.success:

        return END

    return "explainer"