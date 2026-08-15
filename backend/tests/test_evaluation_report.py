import json

import pytest

from backend.evaluation.report import (
    build_deterministic_summary,
    build_live_summary,
    build_ragas_summary,
    build_report,
    build_runtime_summary,
)


def live_result(
    case_id="case_1",
    status="success",
    latency=100.0,
    *,
    llm_calls=1,
    tool_calls=2,
    iterations=1,
    retries=0,
    input_tokens=100,
    output_tokens=50,
    total_tokens=150,
    errors=0,
):
    return {
        "case_id": case_id,
        "status": status,
        "wall_clock_latency_ms": latency,
        "runtime_trace": {
            "metrics": {
                "latency_ms": latency,
                "llm_calls": llm_calls,
                "tool_calls": tool_calls,
                "iterations": iterations,
                "retries": retries,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "errors": errors,
            }
        },
        "result": {
            "final_response": "Test response.",
        },
    }


def test_build_live_summary():

    results = [
        live_result("case_1", "success"),
        live_result("case_2", "success"),
        live_result("case_3", "error"),
    ]

    summary = build_live_summary(results)

    assert summary["total_cases"] == 3
    assert summary["successful_cases"] == 2
    assert summary["failed_cases"] == 1
    assert summary["success_rate"] == pytest.approx(2 / 3)
    assert summary["failure_rate"] == pytest.approx(1 / 3)


def test_build_live_summary_empty():

    summary = build_live_summary([])

    assert summary["total_cases"] == 0
    assert summary["successful_cases"] == 0
    assert summary["failed_cases"] == 0
    assert summary["success_rate"] is None
    assert summary["failure_rate"] is None


def test_build_runtime_summary():

    results = [
        live_result(
            "case_1",
            latency=100,
            llm_calls=1,
            tool_calls=2,
            iterations=2,
            retries=0,
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
        ),
        live_result(
            "case_2",
            latency=300,
            llm_calls=3,
            tool_calls=4,
            iterations=4,
            retries=1,
            input_tokens=200,
            output_tokens=100,
            total_tokens=300,
        ),
    ]

    summary = build_runtime_summary(results)

    assert summary["evaluated_cases"] == 2
    assert summary["avg_latency_ms"] == pytest.approx(200)
    assert summary["avg_trace_latency_ms"] == pytest.approx(200)
    assert summary["avg_llm_calls"] == pytest.approx(2)
    assert summary["avg_tool_calls"] == pytest.approx(3)
    assert summary["avg_iterations"] == pytest.approx(3)
    assert summary["avg_retries"] == pytest.approx(0.5)
    assert summary["avg_input_tokens"] == pytest.approx(150)
    assert summary["avg_output_tokens"] == pytest.approx(75)
    assert summary["avg_total_tokens"] == pytest.approx(225)
    assert summary["runtime_errors"] == 0


def test_build_runtime_summary_ignores_failed_cases():

    results = [
        live_result(
            "case_1",
            "success",
            latency=100,
        ),
        live_result(
            "case_2",
            "error",
            latency=500,
        ),
    ]

    summary = build_runtime_summary(results)

    assert summary["evaluated_cases"] == 1
    assert summary["avg_latency_ms"] == pytest.approx(100)


def test_build_runtime_summary_empty():

    summary = build_runtime_summary([])

    assert summary["evaluated_cases"] == 0
    assert summary["avg_latency_ms"] is None
    assert summary["avg_llm_calls"] is None
    assert summary["avg_tool_calls"] is None
    assert summary["runtime_errors"] == 0


def test_build_deterministic_summary():

    results = [
        {"case_id": "case_1", "passed": True},
        {"case_id": "case_2", "passed": True},
        {"case_id": "case_3", "passed": False},
    ]

    summary = build_deterministic_summary(results)

    assert summary["total_cases"] == 3
    assert summary["passed_cases"] == 2
    assert summary["failed_cases"] == 1
    assert summary["pass_rate"] == pytest.approx(2 / 3)


def test_build_deterministic_summary_supports_success_field():

    results = [
        {"case_id": "case_1", "success": True},
        {"case_id": "case_2", "success": False},
    ]

    summary = build_deterministic_summary(results)

    assert summary["passed_cases"] == 1
    assert summary["failed_cases"] == 1
    assert summary["pass_rate"] == pytest.approx(0.5)


def test_build_deterministic_summary_empty():

    assert build_deterministic_summary([]) is None
    assert build_deterministic_summary(None) is None


def test_build_ragas_summary():

    results = [
        {
            "case_id": "case_1",
            "answer_relevancy": 0.8,
            "factual_correctness": 0.9,
            "faithfulness": 1.0,
            "average_score": 0.9,
            "errors": [],
        },
        {
            "case_id": "case_2",
            "answer_relevancy": 0.6,
            "factual_correctness": 0.7,
            "faithfulness": 0.8,
            "average_score": 0.7,
            "errors": [],
        },
    ]

    summary = build_ragas_summary(results)

    assert summary["total_cases"] == 2

    assert summary["answer_relevancy"]["evaluated_cases"] == 2
    assert summary["answer_relevancy"]["mean"] == pytest.approx(0.7)

    assert summary["factual_correctness"]["mean"] == pytest.approx(0.8)
    assert summary["faithfulness"]["mean"] == pytest.approx(0.9)
    assert summary["average_score"]["mean"] == pytest.approx(0.8)

    assert summary["cases_with_errors"] == 0


def test_build_ragas_summary_ignores_missing_scores():

    results = [
        {
            "case_id": "case_1",
            "answer_relevancy": 0.8,
            "factual_correctness": None,
            "faithfulness": 0.9,
            "average_score": 0.85,
            "errors": [],
        }
    ]

    summary = build_ragas_summary(results)

    assert summary["total_cases"] == 1

    assert summary["factual_correctness"]["evaluated_cases"] == 0
    assert summary["factual_correctness"]["mean"] is None

    assert summary["answer_relevancy"]["mean"] == pytest.approx(0.8)
    assert summary["faithfulness"]["mean"] == pytest.approx(0.9)


def test_build_ragas_summary_counts_errors():

    results = [
        {
            "case_id": "case_1",
            "answer_relevancy": 0.8,
            "factual_correctness": None,
            "faithfulness": None,
            "average_score": 0.8,
            "errors": ["provider error"],
        },
        {
            "case_id": "case_2",
            "answer_relevancy": 0.9,
            "factual_correctness": 0.9,
            "faithfulness": 0.9,
            "average_score": 0.9,
            "errors": [],
        },
    ]

    summary = build_ragas_summary(results)

    assert summary["cases_with_errors"] == 1


def test_build_ragas_summary_empty():

    assert build_ragas_summary([]) is None
    assert build_ragas_summary(None) is None


def test_build_report_combines_all_layers():

    live_report = {
        "evaluation": "nexlytics_live_v1",
        "cases_executed": 2,
        "results": [
            live_result("case_1"),
            live_result(
                "case_2",
                latency=300,
                llm_calls=2,
                tool_calls=3,
                input_tokens=200,
                output_tokens=100,
                total_tokens=300,
            ),
        ],
    }

    deterministic = [
        {"case_id": "case_1", "passed": True},
        {"case_id": "case_2", "passed": False},
    ]

    ragas = [
        {
            "case_id": "case_1",
            "answer_relevancy": 0.8,
            "factual_correctness": 0.9,
            "faithfulness": 1.0,
            "average_score": 0.9,
            "errors": [],
        },
        {
            "case_id": "case_2",
            "answer_relevancy": 0.6,
            "factual_correctness": 0.7,
            "faithfulness": 0.8,
            "average_score": 0.7,
            "errors": [],
        },
    ]

    report = build_report(
        live_report,
        deterministic_results=deterministic,
        ragas_results=ragas,
    )

    assert report["evaluation"] == "nexlytics_v1"

    assert report["summary"]["live"]["total_cases"] == 2
    assert report["summary"]["live"]["success_rate"] == pytest.approx(1.0)

    assert (
        report["summary"]["deterministic"]["pass_rate"]
        == pytest.approx(0.5)
    )

    assert (
        report["summary"]["ragas"]["faithfulness"]["mean"]
        == pytest.approx(0.9)
    )

    assert report["summary"]["runtime"]["avg_tool_calls"] == pytest.approx(2.5)

    assert len(report["cases"]["live"]) == 2
    assert len(report["cases"]["deterministic"]) == 2
    assert len(report["cases"]["ragas"]) == 2


def test_build_report_without_optional_evaluations():

    live_report = {
        "evaluation": "nexlytics_live_v1",
        "results": [
            live_result("case_1"),
        ],
    }

    report = build_report(live_report)

    assert report["summary"]["live"]["total_cases"] == 1
    assert report["summary"]["deterministic"] is None
    assert report["summary"]["ragas"] is None
    assert report["summary"]["runtime"]["avg_latency_ms"] == pytest.approx(100)


def test_report_is_json_serializable():

    live_report = {
        "evaluation": "nexlytics_live_v1",
        "results": [
            live_result("case_1"),
        ],
    }

    report = build_report(live_report)

    encoded = json.dumps(report)

    assert isinstance(encoded, str)
    assert "nexlytics_v1" in encoded