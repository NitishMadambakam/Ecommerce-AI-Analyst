import pytest

from langgraph.graph import (
    StateGraph,
    START,
    END
)

from workflow.graph_builder import GraphBuilder

from workflow.compiled_graph import (
    get_compiled_graph
)


EXPECTED_NODES = {
    "planner",
    "sql_writer",
    "sql_validator",
    "sql_correction",
    "sql_executor",
    "explainer"
}


# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def builder():

    return GraphBuilder()


@pytest.fixture
def compiled_graph(builder):

    return builder.compile()


# ==========================================
# GRAPH CONSTRUCTION
# ==========================================

def test_graph_builder_returns_state_graph(builder):

    graph = builder.build()

    assert isinstance(graph, StateGraph)


def test_all_nodes_registered(builder):

    graph = builder.build()

    assert set(graph.nodes.keys()) == EXPECTED_NODES


def test_total_node_count(builder):

    graph = builder.build()

    assert len(graph.nodes) == 6


# ==========================================
# GRAPH COMPILATION
# ==========================================

def test_graph_compiles_successfully(builder):

    graph = builder.compile()

    assert graph is not None


def test_compiled_graph_supports_invoke(
    compiled_graph
):

    assert callable(compiled_graph.invoke)


def test_compiled_graph_supports_stream(
    compiled_graph
):

    assert callable(compiled_graph.stream)


def test_compiled_graph_supports_async_invoke(
    compiled_graph
):

    assert callable(compiled_graph.ainvoke)


def test_compiled_graph_supports_async_stream(
    compiled_graph
):

    assert callable(compiled_graph.astream)


# ==========================================
# GRAPH STRUCTURE
# ==========================================

def test_compiled_graph_contains_all_nodes(
    compiled_graph
):

    graph = compiled_graph.get_graph()

    assert EXPECTED_NODES.issubset(
        graph.nodes.keys()
    )


def test_start_node_exists(compiled_graph):

    graph = compiled_graph.get_graph()

    assert START in graph.nodes


def test_end_node_exists(compiled_graph):

    graph = compiled_graph.get_graph()

    assert END in graph.nodes


# ==========================================
# GRAPH EDGE TESTS
# ==========================================

@pytest.mark.parametrize(
    "source,target",
    [
        (START, "planner"),
        ("planner", "sql_writer"),
        ("planner", END),
        ("sql_writer", "sql_validator"),
        ("sql_writer", END),
        ("sql_validator", "sql_executor"),
        ("sql_validator", "sql_correction"),
        ("sql_validator", END),
        ("sql_correction", "sql_validator"),
        ("sql_correction", END),
        ("sql_executor", "explainer"),
        ("sql_executor", END),
        ("explainer", END)
    ]
)
def test_expected_graph_edges(
    compiled_graph,
    source,
    target
):

    graph = compiled_graph.get_graph()

    edges = {
        (edge.source, edge.target)
        for edge in graph.edges
    }

    assert (source, target) in edges


# ==========================================
# SECURITY ROUTING
# ==========================================

def test_no_direct_writer_to_executor(
    compiled_graph
):

    graph = compiled_graph.get_graph()

    edges = {
        (edge.source, edge.target)
        for edge in graph.edges
    }

    assert (
        "sql_writer",
        "sql_executor"
    ) not in edges


def test_no_direct_correction_to_executor(
    compiled_graph
):

    graph = compiled_graph.get_graph()

    edges = {
        (edge.source, edge.target)
        for edge in graph.edges
    }

    assert (
        "sql_correction",
        "sql_executor"
    ) not in edges


def test_executor_only_reachable_from_validator(
    compiled_graph
):

    graph = compiled_graph.get_graph()

    incoming_nodes = {
        edge.source
        for edge in graph.edges
        if edge.target == "sql_executor"
    }

    assert incoming_nodes == {
        "sql_validator"
    }


# ==========================================
# GRAPH CACHING
# ==========================================

def test_cached_graph_available():

    graph = get_compiled_graph()

    assert graph is not None


def test_compiled_graph_is_cached():

    first = get_compiled_graph()

    second = get_compiled_graph()

    assert first is second


def test_graph_cache_can_be_cleared():

    first = get_compiled_graph()

    get_compiled_graph.cache_clear()

    second = get_compiled_graph()

    assert first is not second


# ==========================================
# GRAPH INDEPENDENCE
# ==========================================

def test_builder_creates_independent_graphs(builder):

    first = builder.build()

    second = builder.build()

    assert first is not second


def test_compile_creates_independent_graphs(builder):

    first = builder.compile()

    second = builder.compile()

    assert first is not second