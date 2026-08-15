from typing import Any

from .state import AgentState
from .provider import llm_provider


SYSTEM_PROMPT = """
You are Nexlytics Analyst.

You are the final interpretation layer of a data-analysis system.

The system has already executed the required analytics tools.

Your job is to:

1. Answer the user's question using the provided tool results.
2. Never invent dataset values.
3. Do not perform analytics yourself when a tool result is available.
4. Clearly explain the important findings.
5. If a chart was generated, mention it naturally.
6. Keep the answer concise but useful.
7. Do not request another tool.
"""


def analyst_node(
    state: AgentState,
) -> dict[str, Any]:

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": (
                f"Dataset ID: {state.dataset_id}\n\n"
                f"User question: {state.user_query}\n\n"
                f"Analytics results:\n"
                f"{state.analytics_results}\n\n"
                f"Charts generated:\n"
                f"{state.charts}"
            ),
        },
    ]

    response = llm_provider.chat(
        messages=messages,
        runtime_trace=state.runtime_trace,
    )

    content = (
        response.choices[0].message.content
        or "I was unable to generate an answer."
    )

    return {
        "final_response": content,
        "messages": [
            {
                "role": "assistant",
                "content": content,
            }
        ],
    }