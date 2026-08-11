from langgraph.graph import END, START, StateGraph

from ..state import AgentState
from .nodes import analyst_node
from .routing import route_after_analyst
from .tools import execute_tools


def build_graph():

    graph = StateGraph(
        AgentState
    )

    # -----------------------------------------
    # Nodes
    # -----------------------------------------

    graph.add_node(
        "analyst",
        analyst_node,
    )

    graph.add_node(
        "tools",
        execute_tools,
    )

    # -----------------------------------------
    # START
    # -----------------------------------------

    graph.add_edge(
        START,
        "analyst",
    )

    # -----------------------------------------
    # Analyst routing
    # -----------------------------------------

    graph.add_conditional_edges(
        "analyst",
        route_after_analyst,
        {
            "tools": "tools",
            "end": END,
        },
    )

    # -----------------------------------------
    # Tools return to analyst
    # -----------------------------------------

    graph.add_edge(
        "tools",
        "analyst",
    )

    return graph.compile()


analyst_graph = build_graph()