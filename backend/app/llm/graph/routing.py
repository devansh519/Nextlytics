from ..state import AgentState

MAX_ITERATIONS = 5


def route_after_analyst(
    state: AgentState,
) -> str:

    if state.iteration >= MAX_ITERATIONS:
        return "end"

    if not state.messages:
        return "end"

    last_message = state.messages[-1]

    if last_message.get("tool_calls"):
        return "tools"

    return "end"

def route_after_analyst(
    state: AgentState,
) -> str:

    if not state.messages:
        return "end"

    last_message = state.messages[-1]

    if last_message.get("tool_calls"):
        return "tools"

    return "end"