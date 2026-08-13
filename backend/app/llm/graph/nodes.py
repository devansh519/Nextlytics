from typing import Any

from ..analyst import analyst_node as final_analyst_node
from ..planner import planner
from ..state import AgentState
from ..tool_registry import TOOL_FUNCTIONS


def planner_node(
    state: AgentState,
) -> dict[str, Any]:
    plan = planner.plan(
        state.user_query
    )

    return {
        "plan": plan,
        "iteration": state.iteration + 1,
    }


def execute_planned_operation(
    state: AgentState,
) -> dict[str, Any]:

    if state.plan is None:
        return {
            "error": "No analysis plan available."
        }

    operations = state.plan.operations

    if state.current_operation >= len(operations):
        return {}

    operation = operations[
        state.current_operation
    ]

    function = TOOL_FUNCTIONS.get(
        operation.name
    )

    if function is None:
        return {
            "tool_history": [
                *state.tool_history,
                f"{operation.name}:error",
            ],
            "error": (
                f"Unknown analytics operation: "
                f"{operation.name}"
            ),
        }

    dataset_id = state.dataset_id

    if operation.name == "describe_data":

        arguments = {
            "dataset_id": dataset_id,
            "columns": operation.columns,
        }

    elif operation.name == "aggregate_data":

        arguments = {
            "dataset_id": dataset_id,
            "group_by": operation.group_by,
            "metric": operation.metric,
            "aggregation": operation.aggregation,
        }

    elif operation.name == "filter_dataset":

        arguments = {
            "dataset_id": dataset_id,
            "column": operation.column,
            "operator": operation.operator,
            "value": operation.value,
        }

    elif operation.name == "rank_dataset":

        arguments = {
            "dataset_id": dataset_id,
            "column": operation.column,
            "ascending": operation.ascending,
            "limit": operation.limit,
        }

    elif operation.name == "trend_data":

        arguments = {
            "dataset_id": dataset_id,
            "date_column": operation.date_column,
            "metric": operation.metric,
            "aggregation": operation.aggregation,
            "frequency": operation.frequency,
        }

    else:

        return {
            "tool_history": [
                *state.tool_history,
                f"{operation.name}:error",
            ],
            "error": (
                f"Unsupported operation: "
                f"{operation.name}"
            ),
        }

    try:

        result = function(
            **arguments
        )

    except Exception as exc:

        return {
            "tool_history": [
                *state.tool_history,
                f"{operation.name}:error",
            ],
            "error": str(exc),
            "iteration": state.iteration + 1,
        }

    return {
        "analytics_results": [
            *state.analytics_results,
            result,
        ],
        "tool_history": [
            *state.tool_history,
            operation.name,
        ],
        "current_operation": (
            state.current_operation + 1
        ),
        "iteration": state.iteration + 1,
        "error": None,
    }


def create_visualization(
    state: AgentState,
) -> dict[str, Any]:

    if state.plan is None:
        return {
            "error": "No analysis plan available."
        }

    if not state.plan.visualization:
        return {}

    if not state.analytics_results:
        return {
            "error": (
                "Cannot create visualization without "
                "an analytics result."
            )
        }

    from ...tools.visualization_tools import (
        visualization_tools,
    )

    analytics_result = (
        state.analytics_results[-1]
    )

    chart_type = (
        state.plan.chart_type
        or "bar"
    )

    columns = analytics_result.columns

    if len(columns) < 2:
        return {
            "tool_history": [
                *state.tool_history,
                "create_chart:error",
            ],
            "error": (
                "Analytics result does not contain "
                "enough columns for visualization."
            ),
        }

    x = columns[0]
    y = columns[-1]

    try:
        chart = visualization_tools.create_chart(
            analytics_result=analytics_result,
            chart_type=chart_type,
            x=x,
            y=y,
        )

    except Exception as exc:
        return {
            "tool_history": [
                *state.tool_history,
                "create_chart:error",
            ],
            "error": str(exc),
            "iteration": state.iteration + 1,
        }

    return {
        "charts": [
            *state.charts,
            chart,
        ],
        "tool_history": [
            *state.tool_history,
            "create_chart",
        ],
        "iteration": state.iteration + 1,
        "error": None,
    }


def analyst_node(
    state: AgentState,
) -> dict[str, Any]:
    return final_analyst_node(
        state
    )