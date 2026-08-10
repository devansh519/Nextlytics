import json
from typing import Any

from ..tools.analytics_tools import analytics_tools
from .provider import llm_provider


SYSTEM_PROMPT = """
You are Nexlytics Analyst, an AI data analyst.

Your job is to answer questions about the user's uploaded dataset.

Rules:
1. Use the available analytics tools whenever the question requires
   calculations or dataset-specific information.
2. Never invent or estimate dataset values.
3. Do not perform numerical calculations yourself when a tool can
   provide the result.
4. Explain results clearly and concisely.
5. Base insights only on the returned analytics results.
6. If the available tools cannot answer the question, say so clearly.
7. Do not expose internal tool names or implementation details to the user.
"""


AGGREGATE_TOOL = {
    "type": "function",
    "function": {
        "name": "aggregate_data",
        "description": (
            "Group a dataset by a categorical column and calculate "
            "an aggregation over a numeric metric. Use this for "
            "questions such as total revenue by region, average "
            "profit by category, or total sales by customer segment."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "dataset_id": {
                    "type": "string",
                    "description": (
                        "The ID of the dataset being analyzed."
                    ),
                },
                "group_by": {
                    "type": "string",
                    "description": (
                        "The column to group the dataset by."
                    ),
                },
                "metric": {
                    "type": "string",
                    "description": (
                        "The numeric column to analyze."
                    ),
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
                    "description": (
                        "The aggregation operation to perform."
                    ),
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


TOOLS = [
    AGGREGATE_TOOL,
]


TOOL_FUNCTIONS = {
    "aggregate_data": analytics_tools.aggregate_data,
}


class Analyst:

    def __init__(
        self,
        max_iterations: int = 5,
    ) -> None:

        self.max_iterations = max_iterations

    def _execute_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> str:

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

            return result.model_dump_json()

        except Exception as exc:

            return json.dumps(
                {
                    "error": str(exc)
                }
            )

    def analyze(
        self,
        user_query: str,
        dataset_id: str,
    ) -> str:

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

        for _ in range(self.max_iterations):

            response = llm_provider.chat(
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )

            assistant_message = response.choices[0].message

            # No tool call → final answer
            if not assistant_message.tool_calls:

                return (
                    assistant_message.content
                    or "I was unable to generate an answer."
                )

            # Add the assistant tool-call message
            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_message.content,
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

            # Execute every tool call
            for tool_call in assistant_message.tool_calls:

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

                else:

                    tool_result = self._execute_tool(
                        tool_name=tool_name,
                        arguments=arguments,
                    )

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_name,
                        "content": tool_result,
                    }
                )

        return (
            "The analysis required more steps than "
            "the allowed limit."
        )


analyst = Analyst()