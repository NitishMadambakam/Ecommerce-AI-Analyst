import logging

from time import perf_counter

from langsmith import traceable

from agents.planner_agent import planner_agent
from agents.sql_writer_agent import sql_writer_agent
from agents.sql_validator_agent import sql_validator_agent
from agents.sql_executor_agent import sql_executor_agent
from agents.explainer_agent import explainer_agent

from core.exceptions import EcommerceAIError
from core.pipeline_error_handler import pipeline_error_handler

from workflow.graph_state import GraphState

from agents.sql_correction_agent import sql_correction_agent

from core.sql_correction_policy import sql_correction_policy


logger = logging.getLogger(__name__)


# ==========================================
# COMMON NODE UTILITIES
# ==========================================

def build_node_update(
    state,
    stage,
    node_name,
    performance_field,
    start_time,
    updates
):

    performance = state["performance"].model_copy(
        deep=True
    )

    elapsed = perf_counter() - start_time

    previous_time = getattr(
        performance,
        performance_field
    )

    setattr(
        performance,
        performance_field,
        round(previous_time + elapsed, 4)
    )

    return {
        "current_stage": stage,
        "performance": performance,
        "visited_nodes": [
            *state["visited_nodes"],
            node_name
        ],
        **updates
    }


# ==========================================
# NODE ERROR HANDLING
# ==========================================

def handle_node_error(error, stage):

    if isinstance(error, EcommerceAIError):

        pipeline_error = (
            pipeline_error_handler.handle_application_error(
                error=error,
                stage=stage
            )
        )

    else:

        pipeline_error = (
            pipeline_error_handler.handle_unexpected_error(
                stage=stage
            )
        )

    logger.warning(
        "Graph node failed. Stage: %s, Error: %s",
        stage,
        pipeline_error.error_code
    )

    return {
        "status": "error",
        "message": pipeline_error.message,
        "error": pipeline_error
    }


# ==========================================
# 1. PLANNER NODE
# ==========================================

@traceable(
    name="LangGraph Planner Node",
    run_type="chain"
)
def planner_node(state: GraphState) -> dict:

    start_time = perf_counter()

    try:

        plan = planner_agent.plan(
            question=state["question"],
            reference_date=state["reference_date"]
        )

        updates = {
            "plan": plan,
            "status": None,
            "error": None,
            "message": "Query planning completed."
        }

        # Unsupported question

        if plan.intent == "unsupported":

            updates.update({
                "status": "unsupported",
                "message": (
                    "This question is not supported "
                    "by the e-commerce analytics system."
                )
            })

        # Clarification required

        elif plan.needs_clarification:

            updates.update({
                "status": "clarification",
                "message": plan.clarification_question,
                "clarification_question": (
                    plan.clarification_question
                )
            })

    except Exception as error:

        updates = handle_node_error(
            error,
            stage="planner"
        )

    return build_node_update(
        state=state,
        stage="planner",
        node_name="planner",
        performance_field="planning_seconds",
        start_time=start_time,
        updates=updates
    )


# ==========================================
# 2. SQL WRITER NODE
# ==========================================

@traceable(
    name="LangGraph SQL Writer Node",
    run_type="chain"
)
def sql_writer_node(state: GraphState) -> dict:

    start_time = perf_counter()

    try:

        if state["plan"] is None:

            raise ValueError(
                "Query plan is missing."
            )

        generation_result = sql_writer_agent.generate(
            question=state["question"],
            plan=state["plan"]
        )

        updates = {
            "generation_result": generation_result,
            "validation_result": None,
            "status": None,
            "error": None,
            "message": "SQL generation completed."
        }

    except Exception as error:

        updates = handle_node_error(
            error,
            stage="sql_writer"
        )

    return build_node_update(
        state=state,
        stage="sql_writer",
        node_name="sql_writer",
        performance_field="sql_generation_seconds",
        start_time=start_time,
        updates=updates
    )


# ==========================================
# 3. SQL VALIDATOR NODE
# ==========================================

@traceable(
    name="LangGraph SQL Validator Node",
    run_type="chain"
)
def sql_validator_node(state: GraphState) -> dict:

    start_time = perf_counter()

    try:

        if state["plan"] is None:

            raise ValueError(
                "Query plan is missing."
            )

        if state["generation_result"] is None:

            raise ValueError(
                "Generated SQL is missing."
            )

        validation_result = sql_validator_agent.validate(
            generation_result=state["generation_result"],
            plan=state["plan"]
        )

        warnings = list(
            dict.fromkeys([
                *state["warnings"],
                *validation_result.warnings
            ])
        )

        updates = {
            "validation_result": validation_result,
            "warnings": warnings,
            "validation_errors": validation_result.errors.copy(),
            "status": None,
            "error": None,
            "message": "SQL validation completed."
        }

        if not validation_result.is_valid:

            pipeline_error = (
                pipeline_error_handler.handle_validation_failure()
            )

            updates.update({
                "status": "validation_failed",
                "message": pipeline_error.message,
                "error": pipeline_error,
                "previous_sql": (
                    state["generation_result"].sql
                )
            })

    except Exception as error:

        updates = handle_node_error(
            error,
            stage="sql_validator"
        )

    return build_node_update(
        state=state,
        stage="sql_validator",
        node_name="sql_validator",
        performance_field="sql_validation_seconds",
        start_time=start_time,
        updates=updates
    )


# ==========================================
# 4. SQL EXECUTOR NODE
# ==========================================

@traceable(
    name="LangGraph SQL Executor Node",
    run_type="chain"
)
def sql_executor_node(state: GraphState) -> dict:

    start_time = perf_counter()

    try:

        validation_result = state["validation_result"]

        if (
            validation_result is None
            or not validation_result.is_valid
            or not validation_result.validated_sql
            or validation_result.errors
        ):

            raise ValueError(
                "Valid SQL is required before execution."
            )

        execution_result = sql_executor_agent.execute(
            validation_result
        )

        updates = {
            "execution_result": execution_result,
            "status": None,
            "error": None,
            "message": "SQL execution completed."
        }

        if not execution_result.success:

            pipeline_error = (
                pipeline_error_handler.handle_execution_failure(
                    execution_result
                )
            )

            updates.update({
                "status": "execution_failed",
                "message": pipeline_error.message,
                "error": pipeline_error
            })

    except Exception as error:

        updates = handle_node_error(
            error,
            stage="sql_executor"
        )

    return build_node_update(
        state=state,
        stage="sql_executor",
        node_name="sql_executor",
        performance_field="sql_execution_seconds",
        start_time=start_time,
        updates=updates
    )


# ==========================================
# 5. EXPLAINER NODE
# ==========================================

@traceable(
    name="LangGraph Explainer Node",
    run_type="chain"
)
def explainer_node(state: GraphState) -> dict:

    start_time = perf_counter()

    try:

        if state["plan"] is None:

            raise ValueError(
                "Query plan is missing."
            )

        execution_result = state["execution_result"]

        if (
            execution_result is None
            or not execution_result.success
        ):

            raise ValueError(
                "Successful execution result is required."
            )

        explanation = explainer_agent.explain(
            question=state["question"],
            plan=state["plan"],
            execution_result=execution_result
        )

        updates = {
            "explanation": explanation,
            "status": "success",
            "current_stage": "completed",
            "message": explanation.answer,
            "error": None
        }

    except Exception as error:

        updates = handle_node_error(
            error,
            stage="explainer"
        )

    return build_node_update(
        state=state,
        stage="explainer",
        node_name="explainer",
        performance_field="explanation_seconds",
        start_time=start_time,
        updates=updates
    )


# ==========================================
# 6. SQL CORRECTION NODE
# ==========================================

@traceable(
    name="LangGraph SQL Correction Node",
    run_type="chain"
)
def sql_correction_node(state: GraphState) -> dict:

    start_time = perf_counter()

    retry_count = state["sql_retry_count"]

    try:

        # 1. Validate workflow state

        if state["status"] != "validation_failed":

            raise ValueError(
                "SQL correction requires a validation failure."
            )

        if state["plan"] is None:

            raise ValueError(
                "Query plan is missing."
            )

        if not state["previous_sql"]:

            raise ValueError(
                "Previous SQL is missing."
            )

        validation_result = state["validation_result"]

        if (
            validation_result is None
            or validation_result.is_valid
        ):

            raise ValueError(
                "Invalid validation result for correction."
            )

        # 2. Check correction eligibility

        can_retry = sql_correction_policy.can_retry(
            validation_errors=state["validation_errors"],
            retry_count=retry_count,
            max_retries=state["max_sql_retries"]
        )

        if not can_retry:

            pipeline_error = (
                pipeline_error_handler.handle_validation_failure()
            )

            updates = {
                "status": "validation_failed",
                "message": pipeline_error.message,
                "error": pipeline_error
            }

        else:

            # 3. Count the correction attempt

            retry_count += 1

            # 4. Execute correction agent

            generation_result = sql_correction_agent.correct(
                question=state["question"],
                plan=state["plan"],
                previous_sql=state["previous_sql"],
                validation_errors=state["validation_errors"],
                retry_count=retry_count - 1,
                max_retries=state["max_sql_retries"]
            )

            # 5. Reset previous validation state

            updates = {
                "generation_result": generation_result,
                "validation_result": None,
                "execution_result": None,
                "explanation": None,
                "validation_errors": [],
                "sql_retry_count": retry_count,
                "status": None,
                "error": None,
                "message": (
                    f"SQL correction attempt "
                    f"{retry_count} completed."
                )
            }

    except Exception as error:

        updates = handle_node_error(
            error,
            stage="sql_writer"
        )

        updates["sql_retry_count"] = retry_count

    return build_node_update(
        state=state,
        stage="sql_writer",
        node_name="sql_correction",
        performance_field="sql_generation_seconds",
        start_time=start_time,
        updates=updates
    )