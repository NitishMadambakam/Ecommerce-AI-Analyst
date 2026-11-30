from functools import lru_cache

from workflow.graph_builder import graph_builder


@lru_cache(maxsize=1)
def get_compiled_graph():

    return graph_builder.compile()