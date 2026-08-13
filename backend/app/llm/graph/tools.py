import json
from typing import Any

from ..tool_registry import TOOL_FUNCTIONS
from ..state import AgentState
from ...tools.visualization_tools import visualization_tools
from plotly.utils import PlotlyJSONEncoder


def execute_tools(
    state: AgentState,
) -> dict[str, Any]:
    """
    Execute tool calls produced by the Analyst node.

    Analytics tools produce AnalyticsResult objects.
    Visualization uses the latest AnalyticsResult from state
    and produces a ChartResult.
    """

    if not state.messages:
        return {}

    last_message = state.messages[-1]

    tool_calls = last_message.get(
        "tool_calls",
        [],
    )

    if not tool_calls:
        return {}

    messages = list(state.messages)

    analytics_results = list(
        state.analytics_results
    )

    charts = list(
        state.charts
    )

    tool_history = list(
        state.tool_history
    )

    # ========================================================
    # Execute each requested tool
    # ========================================================

    for tool_call in tool_calls:

        tool_name = tool_call["function"]["name"]

        try:

            arguments = json.loads(
                tool_call["function"]["arguments"]
            )

        except json.JSONDecodeError as exc:

            result_content = json.dumps(
                {
                    "error": (
                        "Invalid JSON in tool arguments: "
                        f"{str(exc)}"
                    )
                }
            )

            tool_history.append(
                f"{tool_name}:error"
            )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "name": tool_name,
                    "content": result_content,
                }
            )

            continue

        # ====================================================
        # Visualization tool
        # ====================================================

        if tool_name == "create_chart":

            # -----------------------------------------------
            # Visualization requires an analytics result
            # -----------------------------------------------

            if not analytics_results:

                result_content = json.dumps(
                    {
                        "error": (
                            "No analytics result is "
                            "available for visualization."
                        )
                    }
                )

                tool_history.append(
                    "create_chart:error"
                )

            else:

                try:

                    analytics_result = (
                        analytics_results[-1]
                    )

                    chart_result = (
                        visualization_tools.create_chart(
                            analytics_result=analytics_result,
                            **arguments,
                        )
                    )

                    # ---------------------------------------
                    # Only store chart after successful
                    # creation.
                    # ---------------------------------------

                    charts.append(
                        chart_result
                    )

                    result_content = json.dumps(
                        chart_result.model_dump(),
                        cls=PlotlyJSONEncoder,
                    )

                    tool_history.append(
                        "create_chart"
                    )

                except Exception as exc:

                    print(
                        "\nCREATE CHART ERROR:",
                        exc,
                    )

                    result_content = json.dumps(
                        {
                            "error": str(exc)
                        }
                    )

                    tool_history.append(
                        "create_chart:error"
                    )

            # -----------------------------------------------
            # Return tool result to LLM
            # -----------------------------------------------

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "name": tool_name,
                    "content": result_content,
                }
            )

            continue

        # ====================================================
        # Analytics tools
        # ====================================================

        function = TOOL_FUNCTIONS.get(
            tool_name
        )

        if function is None:

            result_content = json.dumps(
                {
                    "error": (
                        f"Unknown tool: {tool_name}"
                    )
                }
            )

            tool_history.append(
                f"{tool_name}:error"
            )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "name": tool_name,
                    "content": result_content,
                }
            )

            continue

        # ====================================================
        # Execute analytics function
        # ====================================================

        try:

            result = function(
                **arguments
            )

            # -----------------------------------------------
            # Store AnalyticsResult in state
            # -----------------------------------------------

            analytics_results.append(
                result
            )

            result_content = (
                result.model_dump_json()
            )

            tool_history.append(
                tool_name
            )

        except Exception as exc:

            result_content = json.dumps(
                {
                    "error": str(exc)
                }
            )

            tool_history.append(
                f"{tool_name}:error"
            )

        # ====================================================
        # Send result back to LLM
        # ====================================================

        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "name": tool_name,
                "content": result_content,
            }
        )

    # ========================================================
    # Return updated state
    # ========================================================

    return {
        "messages": messages,
        "analytics_results": analytics_results,
        "charts": charts,
        "tool_history": tool_history,
    }