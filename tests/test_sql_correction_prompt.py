from datetime import date

import pytest

from core.agent_schemas import QueryPlan

from prompts.sql_correction_prompt import (
    build_sql_correction_prompt
)


QUESTION = "What was the revenue in October 2026?"

PREVIOUS_SQL = (
    "SELECT SUM(total_price) AS revenue "
    "FROM order_items"
)

VALIDATION_ERRORS = [
    "Unknown column: total_price"
]


# ==========================================
# TEST FIXTURES
# ==========================================

@pytest.fixture
def query_plan():

    return QueryPlan(
        intent="aggregation",
        metrics=["revenue"],
        required_tables=[
            "orders",
            "order_items"
        ],
        start_date=date(2026, 10, 1),
        end_date=date(2026, 11, 1)
    )


@pytest.fixture
def context():

    return {
        "required_tables": [
            "orders",
            "order_items"
        ],
        "schema_context": (
            "TABLE orders\n"
            "order_id INT\n"
            "order_date DATETIME\n"
            "order_status VARCHAR\n"
            "TABLE order_items\n"
            "order_id INT\n"
            "quantity INT\n"
            "unit_price DECIMAL\n"
            "discount_percent DECIMAL"
        ),
        "metric_context": (
            "Revenue = quantity * unit_price "
            "* (1 - discount_percent / 100)"
        ),
        "business_rules": (
            "Revenue includes delivered orders only."
        ),
        "sql_dialect": "MySQL"
    }


@pytest.fixture
def prompt(query_plan, context):

    return build_sql_correction_prompt(
        question=QUESTION,
        query_plan=query_plan,
        context=context,
        previous_sql=PREVIOUS_SQL,
        validation_errors=VALIDATION_ERRORS,
        retry_count=1,
        max_retries=2
    )


# ==========================================
# BASIC PROMPT TESTS
# ==========================================

def test_prompt_is_string(prompt):

    assert isinstance(prompt, str)


def test_prompt_is_not_empty(prompt):

    assert prompt.strip()


def test_original_question(prompt):

    assert QUESTION in prompt


def test_previous_sql(prompt):

    assert PREVIOUS_SQL in prompt


def test_validation_error(prompt):

    assert VALIDATION_ERRORS[0] in prompt


# ==========================================
# QUERY PLAN TESTS
# ==========================================

def test_metric_preserved(prompt):

    assert '"revenue"' in prompt


def test_start_date_preserved(prompt):

    assert "2026-10-01" in prompt


def test_end_date_preserved(prompt):

    assert "2026-11-01" in prompt


def test_query_plan_included(prompt):

    assert "APPROVED QUERY PLAN" in prompt

    assert '"aggregation"' in prompt


# ==========================================
# SCHEMA AND BUSINESS CONTEXT
# ==========================================

def test_allowed_tables(prompt):

    assert "orders, order_items" in prompt


def test_schema_context(prompt, context):

    assert context["schema_context"] in prompt


def test_metric_context(prompt, context):

    assert context["metric_context"] in prompt


def test_business_rules(prompt, context):

    assert context["business_rules"] in prompt


# ==========================================
# RETRY INFORMATION
# ==========================================

def test_retry_count(prompt):

    assert '"correction_attempt": 1' in prompt


def test_maximum_retries(prompt):

    assert '"maximum_correction_attempts": 2' in prompt


def test_second_correction_attempt(
    query_plan,
    context
):

    result = build_sql_correction_prompt(
        question=QUESTION,
        query_plan=query_plan,
        context=context,
        previous_sql=PREVIOUS_SQL,
        validation_errors=VALIDATION_ERRORS,
        retry_count=2,
        max_retries=2
    )

    assert '"correction_attempt": 2' in result


# ==========================================
# MULTIPLE VALIDATION ERRORS
# ==========================================

def test_multiple_validation_errors(
    query_plan,
    context
):

    errors = [
        "Unknown column: total_price",
        "Invalid join condition."
    ]

    result = build_sql_correction_prompt(
        question=QUESTION,
        query_plan=query_plan,
        context=context,
        previous_sql=PREVIOUS_SQL,
        validation_errors=errors,
        retry_count=1,
        max_retries=2
    )

    for error in errors:

        assert error in result


# ==========================================
# SECURITY INSTRUCTIONS
# ==========================================

@pytest.mark.parametrize(
    "instruction",
    [
        "single read-only SELECT query",
        "Never invent tables",
        "Never generate INSERT",
        "Never use blocked functions",
        "Do not bypass validation",
        "untrusted data",
        "Do not return the previous SQL unchanged",
        "Preserve the original analytical intent"
    ]
)
def test_security_instructions(
    prompt,
    instruction
):

    assert instruction in prompt


# ==========================================
# STRUCTURED OUTPUT
# ==========================================

@pytest.mark.parametrize(
    "field",
    [
        "sql:",
        "explanation:",
        "tables_used:",
        "assumptions:"
    ]
)
def test_output_fields(prompt, field):

    assert field in prompt


# ==========================================
# UNICODE SUPPORT
# ==========================================

def test_unicode_question(
    query_plan,
    context
):

    question = "What was the revenue in ₹?"

    result = build_sql_correction_prompt(
        question=question,
        query_plan=query_plan,
        context=context,
        previous_sql=PREVIOUS_SQL,
        validation_errors=VALIDATION_ERRORS,
        retry_count=1,
        max_retries=2
    )

    assert question in result


# ==========================================
# INPUT ISOLATION
# ==========================================

def test_query_plan_not_modified(
    query_plan,
    context
):

    original_plan = query_plan.model_dump()

    build_sql_correction_prompt(
        question=QUESTION,
        query_plan=query_plan,
        context=context,
        previous_sql=PREVIOUS_SQL,
        validation_errors=VALIDATION_ERRORS,
        retry_count=1,
        max_retries=2
    )

    assert query_plan.model_dump() == original_plan


def test_deterministic_prompt(
    query_plan,
    context
):

    arguments = {
        "question": QUESTION,
        "query_plan": query_plan,
        "context": context,
        "previous_sql": PREVIOUS_SQL,
        "validation_errors": VALIDATION_ERRORS,
        "retry_count": 1,
        "max_retries": 2
    }

    first = build_sql_correction_prompt(**arguments)

    second = build_sql_correction_prompt(**arguments)

    assert first == second