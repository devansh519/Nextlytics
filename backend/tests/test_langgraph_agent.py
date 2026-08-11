from backend.app.llm.graph.graph import analyst_graph


DATASET_ID = "6c863711-8091-4af4-9c9e-f108b0650989"


def run_agent(question: str):

    result = analyst_graph.invoke(
        {
            "dataset_id": DATASET_ID,
            "user_query": question,
        }
    )

    print("\n" + "=" * 70)
    print("QUESTION")
    print(question)
    print("=" * 70)

    print("\n--- FINAL RESPONSE ---")
    print(result.get("final_response"))

    print("\n--- TOOL HISTORY ---")
    print(result.get("tool_history"))

    print("\n--- ANALYTICS RESULTS ---")
    analytics_results = result.get(
        "analytics_results",
        [],
    )

    print(len(analytics_results))

    print("\n--- CHARTS ---")
    charts = result.get(
        "charts",
        [],
    )

    print(len(charts))

    print("\n--- ITERATIONS ---")
    print(result.get("iteration"))

    return result


def test_average_profit():

    result = run_agent(
        "What is the average profit?"
    )

    # Final answer must exist
    assert result.get("final_response")

    # Analytics must have been performed
    assert "describe_data" in (
        result.get("tool_history", [])
    )

    # At least one analytics result
    assert len(
        result.get("analytics_results", [])
    ) >= 1

    # No chart should be necessary
    assert len(
        result.get("charts", [])
    ) == 0


def test_monthly_revenue():

    result = run_agent(
        "Show me monthly revenue."
    )

    # Final answer must exist
    assert result.get("final_response")

    tool_history = result.get(
        "tool_history",
        [],
    )

    # Trend analysis must happen
    assert "trend_data" in tool_history

    # Visualization must happen
    assert "create_chart" in tool_history

    # We should have exactly one successful chart
    assert len(
        result.get("charts", [])
    ) == 1

    # Analytics result should exist
    assert len(
        result.get("analytics_results", [])
    ) >= 1