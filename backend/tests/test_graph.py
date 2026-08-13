from backend.app.llm.graph.graph import analyst_graph


DATASET_ID = "6c863711-8091-4af4-9c9e-f108b0650989"


def test_graph_exists():

    assert analyst_graph is not None


def test_graph_state():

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


def test_average_profit_graph():

    result = analyst_graph.invoke(
        {
            "dataset_id": DATASET_ID,
            "user_query": "What is the average profit?",
        }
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


def test_monthly_revenue_graph():

    result = analyst_graph.invoke(
        {
            "dataset_id": DATASET_ID,
            "user_query": "Show me monthly revenue.",
        }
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


def test_profit_by_region_graph():

    result = analyst_graph.invoke(
        {
            "dataset_id": DATASET_ID,
            "user_query": "Show me profit by region.",
        }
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


def test_multi_operation_graph():

    result = analyst_graph.invoke(
        {
            "dataset_id": DATASET_ID,
            "user_query": (
                "Which region has the highest profit "
                "and how does its revenue trend over time?"
            ),
        }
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