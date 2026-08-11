from typing import Any

from ..state import AgentState
from ..provider import llm_provider
from ..analyst import TOOLS


SYSTEM_PROMPT = """
You are Nexlytics Analyst, an AI data analyst.

You answer questions about the user's uploaded dataset.

Rules:

1. Use analytics tools for dataset-specific calculations.
2. Never invent dataset values.
3. Do not manually calculate values when a tool can calculate them.
4. Use multiple tools when necessary.
5. If the user asks for a visualization, create the visualization.
6. Base conclusions only on tool results.
7. Clearly distinguish observations from speculation.
"""


def analyst_node(
    state: AgentState,
) -> dict[str, Any]:

    messages = state.messages

    # First execution
    if not messages:

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    f"Dataset ID: {state.dataset_id}\n\n"
                    f"User question: {state.user_query}"
                ),
            },
        ]

    response = llm_provider.chat(
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    assistant_message = response.choices[0].message

    message = {
        "role": "assistant",
        "content": assistant_message.content,
    }

    if assistant_message.tool_calls:

        message["tool_calls"] = [
            {
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments,
                },
            }
            for tool_call in assistant_message.tool_calls
        ]

    messages = [
        *messages,
        message,
    ]

    result = {
        "messages": messages,
        "iteration": state.iteration + 1,
    }

    if not assistant_message.tool_calls:
        result["final_response"] = (
            assistant_message.content
            or "I was unable to generate an answer."
        )

    return result