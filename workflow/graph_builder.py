from langgraph.graph import (
    StateGraph,
    START,
    END
)

from workflow.graph_state import GraphState

from workflow.graph_nodes import (
    planner_node,
    sql_writer_node,
    sql_validator_node,
    sql_correction_node,
    sql_executor_node,
    explainer_node
)

from workflow.graph_routes import (
    route_after_planner,
    route_after_sql_writer,
    route_after_sql_validator,
    route_after_sql_correction,
    route_after_sql_executor
)


# ==========================================
# GRAPH BUILDER
# ==========================================

class GraphBuilder:

    def build(self):

        # ==========================================
        # 1. INITIALIZE STATE GRAPH
        # ==========================================

        graph = StateGraph(GraphState)

        # ==========================================
        # 2. REGISTER AGENT NODES
        # ==========================================

        graph.add_node(
            "planner",
            planner_node
        )

        graph.add_node(
            "sql_writer",
            sql_writer_node
        )

        graph.add_node(
            "sql_validator",
            sql_validator_node
        )

        graph.add_node(
            "sql_correction",
            sql_correction_node
        )

        graph.add_node(
            "sql_executor",
            sql_executor_node
        )

        graph.add_node(
            "explainer",
            explainer_node
        )

        # ==========================================
        # 3. ENTRY POINT
        # ==========================================

        graph.add_edge(
            START,
            "planner"
        )

        # ==========================================
        # 4. PLANNER ROUTING
        # ==========================================

        graph.add_conditional_edges(
            "planner",
            route_after_planner,
            {
                "sql_writer": "sql_writer",
                END: END
            }
        )

        # ==========================================
        # 5. SQL WRITER ROUTING
        # ==========================================

        graph.add_conditional_edges(
            "sql_writer",
            route_after_sql_writer,
            {
                "sql_validator": "sql_validator",
                END: END
            }
        )

        # ==========================================
        # 6. SQL VALIDATOR ROUTING
        # ==========================================

        graph.add_conditional_edges(
            "sql_validator",
            route_after_sql_validator,
            {
                "sql_executor": "sql_executor",
                "sql_correction": "sql_correction",
                END: END
            }
        )

        # ==========================================
        # 7. SQL CORRECTION ROUTING
        # ==========================================

        graph.add_conditional_edges(
            "sql_correction",
            route_after_sql_correction,
            {
                "sql_validator": "sql_validator",
                END: END
            }
        )

        # ==========================================
        # 8. SQL EXECUTOR ROUTING
        # ==========================================

        graph.add_conditional_edges(
            "sql_executor",
            route_after_sql_executor,
            {
                "explainer": "explainer",
                END: END
            }
        )

        # ==========================================
        # 9. WORKFLOW COMPLETION
        # ==========================================

        graph.add_edge(
            "explainer",
            END
        )

        return graph

    # ==========================================
    # 10. COMPILE GRAPH
    # ==========================================

    def compile(self):

        graph = self.build()

        compiled_graph = graph.compile()

        return compiled_graph


# Shared graph builder

graph_builder = GraphBuilder()