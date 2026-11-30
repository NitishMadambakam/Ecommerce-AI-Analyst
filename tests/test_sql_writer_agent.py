from datetime import date
from unittest.mock import patch

import pytest

from agents.sql_writer_agent import SQLWriterAgent

from core.agent_schemas import (
    QueryPlan,
    SQLGenerationResult
)

from core.exceptions import (
    EcommerceAIError,
    SQLGenerationError,
    LLMServiceUnavailableError,
    LLMAuthenticationError
)


@pytest.fixture
def agent():

    return SQLWriterAgent()


def create_result(sql, tables):

    return SQLGenerationResult(
        sql=sql,
        explanation="Test SQL generation.",
        tables_used=tables,
        assumptions=[]
    )


# ==========================================
# TEST 1: AGGREGATION
# ==========================================

def test_aggregation(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    mock_result = create_result(
        """
        SELECT COUNT(DISTINCT order_id)
            AS total_orders
        FROM orders
        """,
        ["orders"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ) as mock_llm:

        result = agent.generate(
            question="What are the total orders?",
            plan=plan
        )

        assert isinstance(
            result,
            SQLGenerationResult
        )

        assert result.sql == mock_result.sql.strip()

        assert result.tables_used == ["orders"]

        mock_llm.assert_called_once()


# ==========================================
# TEST 2: MULTIPLE METRICS
# ==========================================

def test_multiple_metrics(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["revenue", "gross_profit"],
        required_tables=[
            "orders",
            "order_items"
        ]
    )

    mock_result = create_result(
        """
        SELECT
            ROUND(
                SUM(
                    oi.quantity * oi.unit_price *
                    (1 - COALESCE(
                        oi.discount_percent, 0
                    ) / 100)
                ), 2
            ) AS revenue,

            ROUND(
                SUM(
                    oi.quantity * (
                        oi.unit_price *
                        (1 - COALESCE(
                            oi.discount_percent, 0
                        ) / 100)
                        - oi.cost_price
                    )
                ), 2
            ) AS gross_profit

        FROM orders o

        JOIN order_items oi
            ON o.order_id = oi.order_id

        WHERE o.order_status = 'Delivered'
        """,
        ["orders", "order_items"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ) as mock_llm:

        result = agent.generate(
            question="Show revenue and gross profit",
            plan=plan
        )

        assert "AS revenue" in result.sql

        assert "AS gross_profit" in result.sql

        prompt = mock_llm.call_args.kwargs["prompt"]

        assert "Gross Profit" in prompt

        assert "Revenue" in prompt

        assert "cost_price" in prompt


# ==========================================
# TEST 3: RANKING
# ==========================================

def test_ranking(agent):

    plan = QueryPlan(
        intent="ranking",
        metrics=["revenue"],
        required_tables=[
            "orders",
            "order_items",
            "products",
            "categories"
        ],
        dimensions=[
            "categories.category_name"
        ],
        limit=5,
        sort_order="DESC"
    )

    mock_result = create_result(
        """
        SELECT
            c.category_name,

            ROUND(
                SUM(
                    oi.quantity * oi.unit_price *
                    (1 - COALESCE(
                        oi.discount_percent, 0
                    ) / 100)
                ), 2
            ) AS revenue

        FROM orders o

        JOIN order_items oi
            ON o.order_id = oi.order_id

        JOIN products p
            ON oi.product_id = p.product_id

        JOIN categories c
            ON p.category_id = c.category_id

        WHERE o.order_status = 'Delivered'

        GROUP BY
            c.category_id,
            c.category_name

        ORDER BY revenue DESC, c.category_id ASC

        LIMIT 5
        """,
        [
            "orders",
            "order_items",
            "products",
            "categories"
        ]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ) as mock_llm:

        result = agent.generate(
            question="Top 5 categories by revenue",
            plan=plan
        )

        assert "LIMIT 5" in result.sql

        assert "ORDER BY revenue DESC" in result.sql

        prompt = mock_llm.call_args.kwargs["prompt"]

        assert '"limit": 5' in prompt

        assert '"sort_order": "DESC"' in prompt


# ==========================================
# TEST 4: TREND ANALYSIS
# ==========================================

def test_trend(agent):

    plan = QueryPlan(
        intent="trend",
        metrics=["revenue"],
        required_tables=[
            "orders",
            "order_items"
        ],
        dimensions=["month"],
        start_date=date(2025, 1, 1),
        end_date=date(2026, 1, 1),
        sort_order="ASC"
    )

    mock_result = create_result(
        """
        SELECT
            DATE_FORMAT(
                o.order_date, '%Y-%m'
            ) AS month,

            ROUND(
                SUM(
                    oi.quantity * oi.unit_price *
                    (1 - COALESCE(
                        oi.discount_percent, 0
                    ) / 100)
                ), 2
            ) AS revenue

        FROM orders o

        JOIN order_items oi
            ON o.order_id = oi.order_id

        WHERE o.order_status = 'Delivered'

            AND o.order_date >= '2025-01-01'

            AND o.order_date < '2026-01-01'

        GROUP BY month

        ORDER BY month ASC
        """,
        ["orders", "order_items"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ) as mock_llm:

        result = agent.generate(
            question="Monthly revenue in 2025",
            plan=plan
        )

        assert "DATE_FORMAT" in result.sql

        assert "ORDER BY month ASC" in result.sql

        prompt = mock_llm.call_args.kwargs["prompt"]

        assert "2025-01-01" in prompt

        assert "2026-01-01" in prompt


# ==========================================
# TEST 5: DETAIL QUERY
# ==========================================

def test_detail_query(agent):

    plan = QueryPlan(
        intent="detail",
        required_tables=["products"],
        dimensions=[
            "products.product_name",
            "products.unit_price"
        ]
    )

    mock_result = create_result(
        """
        SELECT
            product_name,
            unit_price
        FROM products
        """,
        ["products"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ):

        result = agent.generate(
            question="Show product names and prices",
            plan=plan
        )

        assert "product_name" in result.sql

        assert "unit_price" in result.sql

        assert result.tables_used == ["products"]


# ==========================================
# TEST 6: AUTOMATIC CONTEXT EXPANSION
# ==========================================

def test_context_expansion(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["revenue"],
        required_tables=["categories"],
        dimensions=[
            "categories.category_name"
        ]
    )

    mock_result = create_result(
        """
        SELECT
            c.category_name,

            ROUND(
                SUM(
                    oi.quantity * oi.unit_price *
                    (1 - COALESCE(
                        oi.discount_percent, 0
                    ) / 100)
                ), 2
            ) AS revenue

        FROM categories c

        JOIN products p
            ON c.category_id = p.category_id

        JOIN order_items oi
            ON p.product_id = oi.product_id

        JOIN orders o
            ON oi.order_id = o.order_id

        WHERE o.order_status = 'Delivered'

        GROUP BY c.category_name
        """,
        [
            "categories",
            "products",
            "order_items",
            "orders"
        ]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ) as mock_llm:

        agent.generate(
            question="Revenue by category",
            plan=plan
        )

        prompt = mock_llm.call_args.kwargs["prompt"]

        for table in [
            "categories",
            "products",
            "order_items",
            "orders"
        ]:

            assert f"TABLE: {table}" in prompt

        assert "TABLE: inventory\n" not in prompt

        assert "TABLE: warehouses\n" not in prompt


# ==========================================
# TEST 7: INVALID METRIC
# ==========================================

def test_invalid_metric(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["fake_metric"],
        required_tables=["orders"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured"
    ) as mock_llm:

        with pytest.raises(EcommerceAIError):

            agent.generate(
                question="Calculate fake metric",
                plan=plan
            )

        mock_llm.assert_not_called()


# ==========================================
# TEST 8: INVALID SQL
# ==========================================

def test_invalid_sql(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    mock_result = create_result(
        "SELECT COUNT( FROM orders",
        ["orders"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ):

        with pytest.raises(SQLGenerationError):

            agent.generate(
                question="Total orders",
                plan=plan
            )


# ==========================================
# TEST 9: UNAUTHORIZED TABLE
# ==========================================

def test_unauthorized_table(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    mock_result = create_result(
        "SELECT COUNT(*) FROM payments",
        ["payments"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value=mock_result
    ):

        with pytest.raises(SQLGenerationError):

            agent.generate(
                question="Total orders",
                plan=plan
            )


# ==========================================
# TEST 10: TEMPORARY FAILURE RECOVERY
# ==========================================

def test_retry_recovery(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    mock_result = create_result(
        """
        SELECT COUNT(DISTINCT order_id)
        AS total_orders
        FROM orders
        """,
        ["orders"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        side_effect=[
            LLMServiceUnavailableError(),
            mock_result
        ]
    ) as mock_llm:

        with patch(
            "core.retry_handler.sleep"
        ) as mock_sleep:

            result = agent.generate(
                question="Total orders",
                plan=plan
            )

            assert result.tables_used == ["orders"]

            assert mock_llm.call_count == 2

            mock_sleep.assert_called_once_with(2.0)


# ==========================================
# TEST 11: AUTHENTICATION FAILURE
# ==========================================

def test_authentication_failure(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        side_effect=LLMAuthenticationError()
    ) as mock_llm:

        with pytest.raises(LLMAuthenticationError):

            agent.generate(
                question="Total orders",
                plan=plan
            )

        mock_llm.assert_called_once()


# ==========================================
# TEST 12: INVALID RESPONSE TYPE
# ==========================================

def test_invalid_response_type(agent):

    plan = QueryPlan(
        intent="aggregation",
        metrics=["total_orders"],
        required_tables=["orders"]
    )

    with patch(
        "agents.sql_writer_agent.llm_service.invoke_structured",
        return_value={
            "sql": "SELECT COUNT(*) FROM orders"
        }
    ):

        with pytest.raises(SQLGenerationError):

            agent.generate(
                question="Total orders",
                plan=plan
            )