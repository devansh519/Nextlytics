from backend.app.llm.state import AgentState
from backend.app.schemas.common import AnalyticsResult
from backend.app.schemas.visualization import ChartResult


def test_agent_state_initialization():

    state = AgentState(
        dataset_id="test-dataset",
        user_query="Show me monthly revenue",
    )

    assert state.dataset_id == "test-dataset"
    assert state.user_query == "Show me monthly revenue"

    assert state.analytics_results == []
    assert state.charts == []
    assert state.tool_history == []

    assert state.final_response is None
    assert state.iteration == 0


def test_agent_state_stores_analytics_result():

    state = AgentState(
        dataset_id="test-dataset",
        user_query="What is total profit?",
    )

    result = AnalyticsResult(
        operation="aggregation",
        data=[
            {
                "profit": 1000,
            }
        ],
        columns=["profit"],
        metadata={
            "dataset_id": "test-dataset",
        },
    )

    state.analytics_results.append(result)

    assert len(state.analytics_results) == 1
    assert (
        state.analytics_results[0].operation
        == "aggregation"
    )


def test_agent_state_stores_chart():

    state = AgentState(
        dataset_id="test-dataset",
        user_query="Show revenue",
    )

    chart = ChartResult(
        chart_type="line",
        figure={
            "data": [],
            "layout": {},
        },
        metadata={
            "dataset_id": "test-dataset",
        },
    )

    state.charts.append(chart)

    assert len(state.charts) == 1
    assert state.charts[0].chart_type == "line"


def test_agent_state_tracks_tool_history():

    state = AgentState(
        dataset_id="test-dataset",
        user_query="Show monthly revenue",
    )

    state.tool_history.append("trend_data")
    state.tool_history.append("create_chart")

    assert state.tool_history == [
        "trend_data",
        "create_chart",
    ]


def test_agent_state_iteration():

    state = AgentState(
        dataset_id="test-dataset",
        user_query="Analyze revenue",
    )

    state.iteration += 1
    state.iteration += 1

    assert state.iteration == 2