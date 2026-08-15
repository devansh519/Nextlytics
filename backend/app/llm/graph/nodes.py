from typing import Any

from ..analyst import analyst_node as final_analyst_node
from ..planner import planner
from ..state import AgentState
from ..tool_registry import TOOL_FUNCTIONS


def planner_node(
    state: AgentState,
) -> dict[str, Any]:

    try:
        plan = planner.plan(
            state.user_query,
            runtime_trace=state.runtime_trace,
        )

    except Exception as exc:

        state.runtime_trace.record_error(
            error_type=type(exc).__name__,
            message=str(exc),
        )

        return {
            "error": str(exc),
            "iteration": state.iteration + 1,
            "runtime_trace": state.runtime_trace,
        }

    state.runtime_trace.record_iteration()

    return {
        "plan": plan,
        "iteration": state.iteration + 1,
        "runtime_trace": state.runtime_trace,
    }


def execute_planned_operation(
    state: AgentState,
) -> dict[str, Any]:

    if state.plan is None:

        state.runtime_trace.record_error(
            error_type="PlanningError",
            message="No analysis plan available.",
        )

        return {
            "error": "No analysis plan available.",
            "runtime_trace": state.runtime_trace,
        }

    operations = state.plan.operations

    if state.current_operation >= len(operations):
        return {
            "runtime_trace": state.runtime_trace,
        }

    operation = operations[
        state.current_operation
    ]

    function = TOOL_FUNCTIONS.get(
        operation.name
    )

    if function is None:

        error_message = (
            f"Unknown analytics operation: "
            f"{operation.name}"
        )

        state.runtime_trace.record_tool_call(
            operation.name,
            success=False,
        )

        state.runtime_trace.record_error(
            error_type="ToolError",
            message=error_message,
        )

        return {
            "tool_history": [
                *state.tool_history,
                f"{operation.name}:error",
            ],
            "error": error_message,
            "runtime_trace": state.runtime_trace,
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

        error_message = (
            f"Unsupported operation: "
            f"{operation.name}"
        )

        state.runtime_trace.record_tool_call(
            operation.name,
            success=False,
        )

        state.runtime_trace.record_error(
            error_type="ToolError",
            message=error_message,
        )

        return {
            "tool_history": [
                *state.tool_history,
                f"{operation.name}:error",
            ],
            "error": error_message,
            "runtime_trace": state.runtime_trace,
        }

    try:

        result = function(
            **arguments
        )

    except Exception as exc:

        state.runtime_trace.record_tool_call(
            operation.name,
            success=False,
        )

        state.runtime_trace.record_error(
            error_type=type(exc).__name__,
            message=str(exc),
        )

        return {
            "tool_history": [
                *state.tool_history,
                f"{operation.name}:error",
            ],
            "error": str(exc),
            "iteration": state.iteration + 1,
            "runtime_trace": state.runtime_trace,
        }

    state.runtime_trace.record_tool_call(
        operation.name,
        success=True,
    )

    state.runtime_trace.record_iteration()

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
        "runtime_trace": state.runtime_trace,
    }


def create_visualization(
    state: AgentState,
) -> dict[str, Any]:

    if state.plan is None:

        state.runtime_trace.record_error(
            error_type="VisualizationError",
            message="No analysis plan available.",
        )

        return {
            "error": "No analysis plan available.",
            "runtime_trace": state.runtime_trace,
        }

    if not state.plan.visualization:
        return {
            "runtime_trace": state.runtime_trace,
        }

    if not state.analytics_results:

        state.runtime_trace.record_tool_call(
            "create_chart",
            success=False,
        )

        state.runtime_trace.record_error(
            error_type="VisualizationError",
            message=(
                "Cannot create visualization without "
                "an analytics result."
            ),
        )

        return {
            "error": (
                "Cannot create visualization without "
                "an analytics result."
            ),
            "runtime_trace": state.runtime_trace,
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

        state.runtime_trace.record_tool_call(
            "create_chart",
            success=False,
        )

        state.runtime_trace.record_error(
            error_type="VisualizationError",
            message=(
                "Analytics result does not contain "
                "enough columns for visualization."
            ),
        )

        return {
            "tool_history": [
                *state.tool_history,
                "create_chart:error",
            ],
            "error": (
                "Analytics result does not contain "
                "enough columns for visualization."
            ),
            "runtime_trace": state.runtime_trace,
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

        state.runtime_trace.record_tool_call(
            "create_chart",
            success=False,
        )

        state.runtime_trace.record_error(
            error_type=type(exc).__name__,
            message=str(exc),
        )

        return {
            "tool_history": [
                *state.tool_history,
                "create_chart:error",
            ],
            "error": str(exc),
            "iteration": state.iteration + 1,
            "runtime_trace": state.runtime_trace,
        }

    state.runtime_trace.record_tool_call(
        "create_chart",
        success=True,
    )

    state.runtime_trace.record_iteration()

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
        "runtime_trace": state.runtime_trace,
    }


def analyst_node(
    state: AgentState,
) -> dict[str, Any]:

    state.runtime_trace.record_iteration()

    result = final_analyst_node(
        state
    )

    state.runtime_trace.finish()

    return {
        **result,
        "runtime_trace": state.runtime_trace,
    }