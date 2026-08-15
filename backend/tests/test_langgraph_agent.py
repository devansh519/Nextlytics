from types import SimpleNamespace

from backend.app.llm.graph.graph import analyst_graph


DATASET_ID = "6c863711-8091-4af4-9c9e-f108b0650989"


def mock_response(content: str):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=content,
                )
            )
        ]
    )


def run_graph(
    monkeypatch,
    question: str,
    planner_response: str,
    analyst_response: str = "Analysis completed.",
):
    responses = [
        mock_response(planner_response),
        mock_response(analyst_response),
    ]

    def mock_chat(**kwargs):
        assert responses, "Unexpected additional LLM call."
        return responses.pop(0)

    monkeypatch.setattr(
        "backend.app.llm.provider.llm_provider.chat",
        mock_chat,
    )

    return analyst_graph.invoke(
        {
            "dataset_id": DATASET_ID,
            "user_query": question,
        }
    )


def test_graph_exists():

    assert analyst_graph is not None


def test_graph_state(monkeypatch):

    analyst_response = mock_response(
        "Test response."
    )

    def mock_chat(**kwargs):
        return analyst_response

    monkeypatch.setattr(
        "backend.app.llm.provider.llm_provider.chat",
        mock_chat,
    )

    result = analyst_graph.invoke(
        {
            "dataset_id": "test-dataset",
            "user_query": "What is the average profit?",
        }
    )

    assert result["dataset_id"] == "test-dataset"

    assert result["user_query"] == (
        "What is the average profit?"
    )


def test_average_profit_graph(monkeypatch):

    planner_response = """
    {
        "operations": [
            {
                "name": "describe_data",
                "columns": ["profit"]
            }
        ],
        "visualization": false,
        "chart_type": null
    }
    """

    result = run_graph(
        monkeypatch,
        "What is the average profit?",
        planner_response,
        "The average profit has been calculated.",
    )

    assert result.get("final_response")

    tool_history = result.get(
        "tool_history",
        [],
    )

    assert "describe_data" in tool_history

    assert len(
        result.get("analytics_results", [])
    ) >= 1

    assert len(
        result.get("charts", [])
    ) == 0


def test_monthly_revenue_graph(monkeypatch):

    planner_response = """
    {
        "operations": [
            {
                "name": "trend_data",
                "date_column": "order_date",
                "metric": "revenue",
                "aggregation": "sum",
                "frequency": "month"
            }
        ],
        "visualization": true,
        "chart_type": "line"
    }
    """

    result = run_graph(
        monkeypatch,
        "Show me monthly revenue.",
        planner_response,
        "Monthly revenue trend has been calculated.",
    )

    tool_history = result.get(
        "tool_history",
        [],
    )

    assert result.get("final_response")

    assert "trend_data" in tool_history

    assert "create_chart" in tool_history

    assert len(
        result.get("analytics_results", [])
    ) >= 1

    assert len(
        result.get("charts", [])
    ) == 1


def test_profit_by_region_graph(monkeypatch):

    planner_response = """
    {
        "operations": [
            {
                "name": "aggregate_data",
                "group_by": "region",
                "metric": "profit",
                "aggregation": "sum"
            }
        ],
        "visualization": true,
        "chart_type": "bar"
    }
    """

    result = run_graph(
        monkeypatch,
        "Show me profit by region.",
        planner_response,
        "Profit by region has been calculated.",
    )

    tool_history = result.get(
        "tool_history",
        [],
    )

    assert result.get("final_response")

    assert "aggregate_data" in tool_history

    assert "create_chart" in tool_history

    assert len(
        result.get("analytics_results", [])
    ) >= 1

    assert len(
        result.get("charts", [])
    ) == 1


def test_multi_operation_graph(monkeypatch):

    planner_response = """
    {
        "operations": [
            {
                "name": "rank_dataset",
                "column": "profit",
                "ascending": false,
                "limit": 1
            },
            {
                "name": "trend_data",
                "date_column": "order_date",
                "metric": "revenue",
                "aggregation": "sum",
                "frequency": "month"
            }
        ],
        "visualization": true,
        "chart_type": "line"
    }
    """

    result = run_graph(
        monkeypatch,
        (
            "Which region has the highest profit "
            "and how does its revenue trend over time?"
        ),
        planner_response,
        "The highest-profit region and its revenue trend have been analyzed.",
    )

    tool_history = result.get(
        "tool_history",
        [],
    )

    assert result.get("final_response")

    assert "rank_dataset" in tool_history

    assert "trend_data" in tool_history

    assert "create_chart" in tool_history

    assert len(
        result.get("analytics_results", [])
    ) >= 2

    assert len(
        result.get("charts", [])
    ) == 1