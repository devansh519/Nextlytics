from ..state import AgentState


def route_after_planner(
    state: AgentState,
) -> str:

    if state.plan is None:
        return "analyst"

    if not state.plan.operations:

        if state.plan.visualization:
            return "visualization"

        return "analyst"

    return "execute"


def route_after_tool(
    state: AgentState,
) -> str:

    if state.error is not None:
        return "analyst"

    if state.plan is None:
        return "analyst"

    if (
        state.current_operation
        < len(state.plan.operations)
    ):
        return "execute"

    if state.plan.visualization:
        return "visualization"

    return "analyst"