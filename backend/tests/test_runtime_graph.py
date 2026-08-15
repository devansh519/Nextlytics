from types import SimpleNamespace

from backend.app.llm.graph.graph import analyst_graph


DATASET_ID = "0b78ed8b-d8e9-448d-9d02-da5fc76e5978"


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


def run_graph(monkeypatch):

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

    analyst_response = (
        "The average profit has been calculated."
    )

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
            "user_query": "What is the average profit?",
        }
    )


def test_runtime_metrics_from_graph(monkeypatch):

    result = run_graph(monkeypatch)

    trace = result.get("runtime_trace")

    assert trace is not None

    metrics = trace.metrics

    # Runtime measurement
    assert metrics.latency_ms > 0

    # Real analytics tool execution
    assert metrics.tool_calls >= 1

    # Graph executed multiple stages
    assert metrics.iterations >= 1

    # No LLM provider call is made because the LLM is mocked.
    assert metrics.llm_calls == 0

    assert metrics.input_tokens == 0
    assert metrics.output_tokens == 0
    assert metrics.total_tokens == 0

    assert metrics.errors == 0


def test_runtime_trace_contains_events(monkeypatch):

    result = run_graph(monkeypatch)

    trace = result.get("runtime_trace")

    assert trace is not None
    assert len(trace.events) > 0

    event_types = [
        event["type"]
        for event in trace.events
    ]

    assert "iteration" in event_types

    assert "tool_call" in event_types

    assert "trace_complete" in event_types

    # LLM events are intentionally absent because
    # the provider is mocked.
    assert "llm_call_start" not in event_types
    assert "llm_call_end" not in event_types