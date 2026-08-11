import json
from typing import Any

from ..schemas.common import AnalyticsResult
from ..schemas.visualization import ChartResult
from ..tools.analytics_tools import analytics_tools
from ..tools.visualization_tools import visualization_tools
from .provider import llm_provider
from .state import AgentState


SYSTEM_PROMPT = """
You are Nexlytics Analyst, an AI data analyst.

Your job is to answer questions about the user's uploaded dataset.

Rules:

1. Use analytics tools whenever the question requires
   dataset-specific calculations or information.

2. Never invent dataset values.

3. Do not perform numerical calculations yourself when
   a tool can provide the result.

4. You may use multiple tools when necessary.

5. You may call tools sequentially when the result of one
   analysis is needed for the next analysis.

6. If the user asks for a chart or visualization, first
   perform the necessary analytics operation and then use
   the create_chart tool.

7. create_chart operates on the most recent analytics result.

8. Base insights only on returned analytics results.

9. Clearly distinguish observations from speculation.
   Do not claim that the dataset proves a cause unless
   the data actually supports that conclusion.

10. If the available tools cannot answer the question,
    say so clearly.

11. Do not expose internal tool names or implementation
    details to the user.

12. Treat the dataset as the source of truth.
"""


# ============================================================
# ANALYTICS TOOL DEFINITIONS
# ============================================================

AGGREGATE_TOOL = {
    "type": "function",
    "function": {
        "name": "aggregate_data",
        "description": (
            "Group a dataset by a column and calculate an "
            "aggregation over a metric. Use for questions "
            "such as total revenue by region, average profit "
            "by category, or sales by segment."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "dataset_id": {
                    "type": "string",
                    "description": "ID of the dataset.",
                },
                "group_by": {
                    "type": "string",
                    "description": "Column to group by.",
                },
                "metric": {
                    "type": "string",
                    "description": "Numeric column to analyze.",
                },
                "aggregation": {
                    "type": "string",
                    "enum": [
                        "sum",
                        "mean",
                        "median",
                        "min",
                        "max",
                        "count",
                    ],
                    "description": "Aggregation operation.",
                },
            },
            "required": [
                "dataset_id",
                "group_by",
                "metric",
                "aggregation",
            ],
        },
    },
}


DESCRIBE_TOOL = {
    "type": "function",
    "function": {
        "name": "describe_data",
        "description": (
            "Calculate descriptive statistics for numeric "
            "columns. Use for questions about averages, "
            "medians, minimums, maximums, standard deviation, "
            "or general numeric statistics."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "dataset_id": {
                    "type": "string",
                    "description": "ID of the dataset.",
                },
                "columns": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": (
                        "Optional numeric columns to analyze. "
                        "Leave empty to analyze available "
                        "numeric columns."
                    ),
                },
            },
            "required": [
                "dataset_id",
            ],
        },
    },
}


FILTER_TOOL = {
    "type": "function",
    "function": {
        "name": "filter_dataset",
        "description": (
            "Filter rows using a column, comparison operator, "
            "and value. Use when the user asks about a specific "
            "region, category, customer segment, price range, "
            "or other condition."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "dataset_id": {
                    "type": "string",
                    "description": "ID of the dataset.",
                },
                "column": {
                    "type": "string",
                    "description": "Column to filter.",
                },
                "operator": {
                    "type": "string",
                    "enum": [
                        "==",
                        "!=",
                        ">",
                        ">=",
                        "<",
                        "<=",
                    ],
                    "description": "Comparison operator.",
                },
                "value": {
                    "description": "Value to compare against."
                },
            },
            "required": [
                "dataset_id",
                "column",
                "operator",
                "value",
            ],
        },
    },
}


RANK_TOOL = {
    "type": "function",
    "function": {
        "name": "rank_dataset",
        "description": (
            "Rank rows by a numeric column and optionally "
            "return the top or bottom N rows. Use for questions "
            "such as top 5 products, highest profit orders, "
            "or lowest revenue regions."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "dataset_id": {
                    "type": "string",
                    "description": "ID of the dataset.",
                },
                "column": {
                    "type": "string",
                    "description": "Column used for ranking.",
                },
                "ascending": {
                    "type": "boolean",
                    "description": (
                        "False for highest values first, "
                        "True for lowest values first."
                    ),
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of rows to return.",
                },
            },
            "required": [
                "dataset_id",
                "column",
            ],
        },
    },
}


TREND_TOOL = {
    "type": "function",
    "function": {
        "name": "trend_data",
        "description": (
            "Analyze a numeric metric over time. Use for "
            "questions about daily, weekly, monthly, "
            "quarterly, or yearly trends."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "dataset_id": {
                    "type": "string",
                    "description": "ID of the dataset.",
                },
                "date_column": {
                    "type": "string",
                    "description": "Datetime column.",
                },
                "metric": {
                    "type": "string",
                    "description": "Numeric metric to analyze.",
                },
                "aggregation": {
                    "type": "string",
                    "enum": [
                        "sum",
                        "mean",
                        "median",
                        "min",
                        "max",
                        "count",
                    ],
                    "description": "Aggregation operation.",
                },
                "frequency": {
                    "type": "string",
                    "enum": [
                        "day",
                        "week",
                        "month",
                        "quarter",
                        "year",
                    ],
                    "description": "Time grouping frequency.",
                },
            },
            "required": [
                "dataset_id",
                "date_column",
                "metric",
            ],
        },
    },
}


# ============================================================
# VISUALIZATION TOOL DEFINITION
# ============================================================

CREATE_CHART_TOOL = {
    "type": "function",
    "function": {
        "name": "create_chart",
        "description": (
            "Create a chart from the most recent analytics "
            "result. Use this when the user asks to show, "
            "plot, graph, or visualize the analysis."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "chart_type": {
                    "type": "string",
                    "enum": [
                        "bar",
                        "line",
                        "scatter",
                        "pie",
                    ],
                    "description": "Type of chart to create.",
                },
                "x": {
                    "type": "string",
                    "description": "Column for the x-axis.",
                },
                "y": {
                    "type": "string",
                    "description": "Column for the y-axis.",
                },
                "title": {
                    "type": "string",
                    "description": "Optional chart title.",
                },
            },
            "required": [
                "chart_type",
                "x",
                "y",
            ],
        },
    },
}


# ============================================================
# ALL TOOLS AVAILABLE TO THE LLM
# ============================================================

TOOLS = [
    AGGREGATE_TOOL,
    DESCRIBE_TOOL,
    FILTER_TOOL,
    RANK_TOOL,
    TREND_TOOL,
    CREATE_CHART_TOOL,
]


# ============================================================
# DETERMINISTIC ANALYTICS FUNCTIONS
# ============================================================

TOOL_FUNCTIONS = {
    "aggregate_data": analytics_tools.aggregate_data,
    "describe_data": analytics_tools.describe_data,
    "filter_dataset": analytics_tools.filter_dataset,
    "rank_dataset": analytics_tools.rank_dataset,
    "trend_data": analytics_tools.trend_data,
}


class Analyst:

    def __init__(
        self,
        max_iterations: int = 5,
    ) -> None:

        self.max_iterations = max_iterations

    # ========================================================
    # STATE HELPERS
    # ========================================================

    def _get_latest_analytics_result(
        self,
        state: AgentState,
    ) -> AnalyticsResult | None:

        if not state.analytics_results:
            return None

        return state.analytics_results[-1]

    # ========================================================
    # VISUALIZATION EXECUTION
    # ========================================================

    def _execute_visualization_tool(
        self,
        state: AgentState,
        arguments: dict[str, Any],
    ) -> str:

        analytics_result = (
            self._get_latest_analytics_result(state)
        )

        if analytics_result is None:

            return json.dumps(
                {
                    "error": (
                        "No analytics result is available "
                        "for visualization."
                    )
                }
            )

        try:

            result = visualization_tools.create_chart(
                analytics_result=analytics_result,
                **arguments,
            )

            state.charts.append(result)

            return result.model_dump_json()

        except Exception as exc:

            return json.dumps(
                {
                    "error": str(exc)
                }
            )

    # ========================================================
    # GENERAL TOOL EXECUTION
    # ========================================================

    def _execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        state: AgentState,
    ) -> str:

        # ----------------------------------------------------
        # Visualization tool
        # ----------------------------------------------------

        if tool_name == "create_chart":

            state.tool_history.append(
                tool_name
            )

            return self._execute_visualization_tool(
                state=state,
                arguments=arguments,
            )

        # ----------------------------------------------------
        # Analytics tools
        # ----------------------------------------------------

        function = TOOL_FUNCTIONS.get(tool_name)

        if function is None:

            return json.dumps(
                {
                    "error": (
                        f"Unknown tool: {tool_name}"
                    )
                }
            )

        try:

            result = function(**arguments)

            # Store analytics result in state
            if isinstance(
                result,
                AnalyticsResult,
            ):
                state.analytics_results.append(
                    result
                )

            state.tool_history.append(
                tool_name
            )

            return result.model_dump_json()

        except Exception as exc:

            state.tool_history.append(
                f"{tool_name}:error"
            )

            return json.dumps(
                {
                    "error": str(exc)
                }
            )

    # ========================================================
    # MAIN ANALYST LOOP
    # ========================================================

    def analyze(
        self,
        user_query: str,
        dataset_id: str,
    ) -> str:

        state = self.analyze_with_state(
            user_query=user_query,
            dataset_id=dataset_id,
        )

        return state.final_response or (
            "I was unable to generate an answer."
        )

        # ----------------------------------------------------
        # Create state for this analysis request
        # ----------------------------------------------------

        state = AgentState(
            dataset_id=dataset_id,
            user_query=user_query,
        )

        # ----------------------------------------------------
        # Initial conversation
        # ----------------------------------------------------

        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    f"Dataset ID: {dataset_id}\n\n"
                    f"User question: {user_query}"
                ),
            },
        ]

        # ----------------------------------------------------
        # Agent loop
        # ----------------------------------------------------

        for iteration in range(
            self.max_iterations
        ):

            state.iteration = iteration + 1

            response = llm_provider.chat(
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )

            assistant_message = (
                response.choices[0].message
            )

            # ------------------------------------------------
            # Final response
            # ------------------------------------------------

            if not assistant_message.tool_calls:

                final_response = (
                    assistant_message.content
                    or "I was unable to generate an answer."
                )

                state.final_response = final_response

                return final_response

            # ------------------------------------------------
            # Add assistant tool-call message
            # ------------------------------------------------

            messages.append(
                {
                    "role": "assistant",
                    "content": (
                        assistant_message.content
                    ),
                    "tool_calls": [
                        {
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": (
                                    tool_call.function.name
                                ),
                                "arguments": (
                                    tool_call.function.arguments
                                ),
                            },
                        }
                        for tool_call
                        in assistant_message.tool_calls
                    ],
                }
            )

            # ------------------------------------------------
            # Execute requested tools
            # ------------------------------------------------

            for tool_call in (
                assistant_message.tool_calls
            ):

                tool_name = (
                    tool_call.function.name
                )

                try:

                    arguments = json.loads(
                        tool_call.function.arguments
                    )

                except json.JSONDecodeError:

                    tool_result = json.dumps(
                        {
                            "error": (
                                "Tool arguments were "
                                "not valid JSON."
                            )
                        }
                    )

                    state.tool_history.append(
                        f"{tool_name}:invalid_json"
                    )

                else:

                    tool_result = (
                        self._execute_tool(
                            tool_name=tool_name,
                            arguments=arguments,
                            state=state,
                        )
                    )

                # ------------------------------------------------
                # Feed tool result back to LLM
                # ------------------------------------------------

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": (
                            tool_call.id
                        ),
                        "name": tool_name,
                        "content": tool_result,
                    }
                )

        # ----------------------------------------------------
        # Maximum iteration protection
        # ----------------------------------------------------

        state.final_response = (
            "The analysis required more steps "
            "than the allowed limit."
        )

        return state.final_response

    def analyze_with_state(
        self,
        user_query: str,
        dataset_id: str,
    ) -> AgentState:

        state = AgentState(
            dataset_id=dataset_id,
            user_query=user_query,
        )

        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    f"Dataset ID: {dataset_id}\n\n"
                    f"User question: {user_query}"
                ),
            },
        ]

        for iteration in range(self.max_iterations):

            state.iteration = iteration + 1

            response = llm_provider.chat(
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )

            assistant_message = response.choices[0].message

            if not assistant_message.tool_calls:

                state.final_response = (
                    assistant_message.content
                    or "I was unable to generate an answer."
                )

                return state

            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_message.content,
                    "tool_calls": [
                        {
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": (
                                    tool_call.function.arguments
                                ),
                            },
                        }
                        for tool_call in assistant_message.tool_calls
                    ],
                }
            )

            for tool_call in assistant_message.tool_calls:

                tool_name = tool_call.function.name

                try:

                    arguments = json.loads(
                        tool_call.function.arguments
                    )

                except json.JSONDecodeError:

                    tool_result = json.dumps(
                        {
                            "error": (
                                "Tool arguments were "
                                "not valid JSON."
                            )
                        }
                    )

                else:

                    tool_result = self._execute_tool(
                        tool_name=tool_name,
                        arguments=arguments,
                        state=state,
                    )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_name,
                        "content": tool_result,
                    }
                )

        state.final_response = (
            "The analysis required more steps "
            "than the allowed limit."
        )

        return state


analyst = Analyst()