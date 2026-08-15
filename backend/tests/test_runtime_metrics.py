from time import sleep

from backend.observability.metrics import RuntimeMetrics
from backend.observability.trace import RuntimeTrace


def test_runtime_metrics_initial_state():

    metrics = RuntimeMetrics()

    assert metrics.llm_calls == 0
    assert metrics.tool_calls == 0
    assert metrics.retries == 0
    assert metrics.iterations == 0
    assert metrics.input_tokens == 0
    assert metrics.output_tokens == 0
    assert metrics.total_tokens == 0
    assert metrics.errors == 0


def test_latency_is_measured():

    metrics = RuntimeMetrics()

    sleep(0.01)

    metrics.finish()

    assert metrics.latency_ms > 0


def test_llm_call_metrics():

    metrics = RuntimeMetrics()

    metrics.record_llm_call(
        input_tokens=100,
        output_tokens=50,
    )

    metrics.record_llm_call(
        input_tokens=25,
        output_tokens=25,
    )

    assert metrics.llm_calls == 2
    assert metrics.input_tokens == 125
    assert metrics.output_tokens == 75
    assert metrics.total_tokens == 200


def test_tool_retry_iteration_and_error_metrics():

    metrics = RuntimeMetrics()

    metrics.record_tool_call()
    metrics.record_tool_call()
    metrics.record_retry()
    metrics.record_iteration()
    metrics.record_iteration()
    metrics.record_error()

    assert metrics.tool_calls == 2
    assert metrics.retries == 1
    assert metrics.iterations == 2
    assert metrics.errors == 1


def test_metrics_to_dict():

    metrics = RuntimeMetrics()

    metrics.record_llm_call(
        input_tokens=100,
        output_tokens=50,
    )

    metrics.record_tool_call()
    metrics.record_iteration()
    metrics.finish()

    result = metrics.to_dict()

    assert result["llm_calls"] == 1
    assert result["tool_calls"] == 1
    assert result["iterations"] == 1
    assert result["input_tokens"] == 100
    assert result["output_tokens"] == 50
    assert result["total_tokens"] == 150
    assert result["latency_ms"] >= 0


def test_trace_records_events():

    trace = RuntimeTrace()

    trace.start_llm_call()

    trace.finish_llm_call(
        input_tokens=100,
        output_tokens=50,
    )

    trace.record_tool_call(
        "describe_data",
        success=True,
    )

    trace.record_iteration()

    trace.finish()

    result = trace.to_dict()

    assert result["metrics"]["llm_calls"] == 1
    assert result["metrics"]["tool_calls"] == 1
    assert result["metrics"]["iterations"] == 1

    event_types = [
        event["type"]
        for event in result["events"]
    ]

    assert "llm_call_start" in event_types
    assert "llm_call_end" in event_types
    assert "tool_call" in event_types
    assert "iteration" in event_types
    assert "trace_complete" in event_types


def test_trace_records_failed_tool():

    trace = RuntimeTrace()

    trace.record_tool_call(
        "filter_dataset",
        success=False,
    )

    result = trace.to_dict()

    assert result["metrics"]["tool_calls"] == 1
    assert result["metrics"]["errors"] == 1

    event = result["events"][0]

    assert event["type"] == "tool_call"
    assert event["tool"] == "filter_dataset"
    assert event["success"] is False


def test_trace_records_retry_and_error():

    trace = RuntimeTrace()

    trace.record_retry(
        reason="rate_limit",
    )

    trace.record_error(
        error_type="RateLimitError",
        message="Rate limit exceeded",
    )

    result = trace.to_dict()

    assert result["metrics"]["retries"] == 1
    assert result["metrics"]["errors"] == 1

    assert result["events"][0]["type"] == "retry"
    assert result["events"][0]["reason"] == "rate_limit"

    assert result["events"][1]["type"] == "error"
    assert result["events"][1]["error_type"] == "RateLimitError"