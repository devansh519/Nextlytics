from langgraph.graph import END, START, StateGraph

from ..state import AgentState
from .nodes import (
    analyst_node,
    create_visualization,
    execute_planned_operation,
    planner_node,
)
from .routing import (
    route_after_planner,
    route_after_tool,
)


def build_analyst_graph():

    graph = StateGraph(AgentState)

    graph.add_node(
        "planner",
        planner_node,
    )

    graph.add_node(
        "execute",
        execute_planned_operation,
    )

    graph.add_node(
        "visualization",
        create_visualization,
    )

    graph.add_node(
        "analyst",
        analyst_node,
    )

    graph.add_edge(
        START,
        "planner",
    )

    graph.add_conditional_edges(
        "planner",
        route_after_planner,
        {
            "execute": "execute",
            "visualization": "visualization",
            "analyst": "analyst",
        },
    )

    graph.add_conditional_edges(
        "execute",
        route_after_tool,
        {
            "execute": "execute",
            "visualization": "visualization",
            "analyst": "analyst",
        },
    )

    graph.add_edge(
        "visualization",
        "analyst",
    )

    graph.add_edge(
        "analyst",
        END,
    )

    return graph.compile()


analyst_graph = build_analyst_graph()