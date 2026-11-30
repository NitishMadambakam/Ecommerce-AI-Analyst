from datetime import date
from uuid import UUID

import pytest

from workflow.graph_state import (
    GraphState,
    create_initial_state
)


QUESTION = "What are the total orders?"


# ==========================================
# 1. INITIAL STATE
# ==========================================

def test_initial_state():

    state = create_initial_state(QUESTION)

    assert state["question"] == QUESTION

    assert state["status"] is None

    assert state["current_stage"] == "input"

    assert state["message"] == "Workflow initialized."

    assert state["error"] is None


# ==========================================
# 2. ALL STATE FIELDS
# ==========================================

def test_all_state_fields():

    state = create_initial_state(QUESTION)

    assert set(state.keys()) == set(
        GraphState.__annotations__.keys()
    )


# ==========================================
# 3. REQUEST ID
# ==========================================

def test_request_id():

    state = create_initial_state(QUESTION)

    request_id = UUID(state["request_id"])

    assert request_id.version == 4


# ==========================================
# 4. UNIQUE REQUEST IDS
# ==========================================

def test_unique_request_ids():

    first = create_initial_state(QUESTION)

    second = create_initial_state(QUESTION)

    assert first["request_id"] != second["request_id"]


# ==========================================
# 5. QUESTION NORMALIZATION
# ==========================================

def test_question_normalization():

    state = create_initial_state(
        "   What are the total orders?   "
    )

    assert state["question"] == QUESTION


# ==========================================
# 6. REFERENCE DATE
# ==========================================

def test_reference_date():

    reference_date = date(2026, 11, 28)

    state = create_initial_state(
        QUESTION,
        reference_date=reference_date
    )

    assert state["reference_date"] == reference_date


# ==========================================
# 7. DEFAULT REFERENCE DATE
# ==========================================

def test_default_reference_date():

    state = create_initial_state(QUESTION)

    assert state["reference_date"] is None


# ==========================================
# 8. AGENT OUTPUTS
# ==========================================

def test_initial_agent_outputs():

    state = create_initial_state(QUESTION)

    fields = [
        "plan",
        "generation_result",
        "validation_result",
        "execution_result",
        "explanation"
    ]

    for field in fields:

        assert state[field] is None


# ==========================================
# 9. DEFAULT RETRY CONFIGURATION
# ==========================================

def test_default_retry_configuration():

    state = create_initial_state(QUESTION)

    assert state["sql_retry_count"] == 0

    assert state["max_sql_retries"] == 2

    assert state["validation_errors"] == []

    assert state["previous_sql"] is None


# ==========================================
# 10. CUSTOM RETRY CONFIGURATION
# ==========================================

@pytest.mark.parametrize(
    "max_retries",
    [0, 1, 2, 3]
)
def test_custom_retry_configuration(max_retries):

    state = create_initial_state(
        QUESTION,
        max_sql_retries=max_retries
    )

    assert state["max_sql_retries"] == max_retries


# ==========================================
# 11. INVALID RETRY CONFIGURATION
# ==========================================

@pytest.mark.parametrize(
    "max_retries",
    [-1, 4, 100, "2", None, True, 1.5]
)
def test_invalid_retry_configuration(max_retries):

    with pytest.raises(ValueError):

        create_initial_state(
            QUESTION,
            max_sql_retries=max_retries
        )


# ==========================================
# 12. PERFORMANCE INITIALIZATION
# ==========================================

def test_performance_initialization():

    state = create_initial_state(QUESTION)

    performance = state["performance"]

    for value in performance.model_dump().values():

        assert value == 0


# ==========================================
# 13. USAGE INITIALIZATION
# ==========================================

def test_usage_initialization():

    state = create_initial_state(QUESTION)

    usage = state["usage"]

    for value in usage.model_dump().values():

        assert value == 0

    assert state["usage_before"] == {}


# ==========================================
# 14. WORKFLOW HISTORY
# ==========================================

def test_workflow_history():

    state = create_initial_state(QUESTION)

    assert state["visited_nodes"] == []

    assert state["warnings"] == []


# ==========================================
# 15. CLARIFICATION INITIALIZATION
# ==========================================

def test_clarification_initialization():

    state = create_initial_state(QUESTION)

    assert state["clarification_question"] is None


# ==========================================
# 16. INVALID QUESTIONS
# ==========================================

@pytest.mark.parametrize(
    "question",
    [
        None,
        100,
        "",
        "   ",
        "a" * 2001,
        [],
        {}
    ]
)
def test_invalid_questions(question):

    with pytest.raises(ValueError):

        create_initial_state(question)


# ==========================================
# 17. MAXIMUM QUESTION LENGTH
# ==========================================

def test_maximum_question_length():

    question = "a" * 2000

    state = create_initial_state(question)

    assert len(state["question"]) == 2000


# ==========================================
# 18. INVALID REFERENCE DATE
# ==========================================

@pytest.mark.parametrize(
    "reference_date",
    [
        "2026-11-28",
        20261128,
        []
    ]
)
def test_invalid_reference_date(reference_date):

    with pytest.raises(ValueError):

        create_initial_state(
            QUESTION,
            reference_date=reference_date
        )


# ==========================================
# 19. STATE ISOLATION
# ==========================================

def test_state_isolation():

    first = create_initial_state(QUESTION)

    second = create_initial_state(QUESTION)

    first["warnings"].append(
        "Test warning."
    )

    first["validation_errors"].append(
        "Invalid SQL."
    )

    first["visited_nodes"].append(
        "planner"
    )

    first["sql_retry_count"] = 1

    first["usage_before"]["total_requests"] = 10

    first["performance"].planning_seconds = 1.5

    first["usage"].total_requests = 2

    assert second["warnings"] == []

    assert second["validation_errors"] == []

    assert second["visited_nodes"] == []

    assert second["sql_retry_count"] == 0

    assert second["usage_before"] == {}

    assert second["performance"].planning_seconds == 0

    assert second["usage"].total_requests == 0