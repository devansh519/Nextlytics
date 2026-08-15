"""
Deterministic unit tests for the Phase 2 evaluation framework.

These tests NEVER make real LLM calls and never invoke the analyst graph.
They use synthetic dictionaries / state objects and injectable fakes.
"""

from __future__ import annotations

import pandas as pd
import pytest

from backend.evaluation.deterministic import (
    aggregate_metrics,
    category_metrics,
    classify_errors,
    compare_numeric,
    compare_operations,
    compare_parameters,
    compare_visualization,
    compute_references,
    execution_success,
    failures_by_category,
    is_rate_limit,
    task_success,
    values_close,
)
from backend.evaluation.runner import run_evaluation


# ---------------------------------------------------------------------------
# 1. Operation comparison
# ---------------------------------------------------------------------------


def test_operation_comparison_ignores_create_chart():
    expected = ["rank_dataset", "trend_data"]
    tool_history = ["rank_dataset", "trend_data", "create_chart"]

    result = compare_operations(expected, tool_history)

    assert result["accuracy"] == 1.0
    assert result["matched"] == 2
    assert result["presence"] == {
        "rank_dataset": "success",
        "trend_data": "success",
    }
    assert result["actual_operations"] == [
        "rank_dataset",
        "trend_data",
    ]


def test_operation_comparison_missing_operation():
    expected = ["describe_data"]
    tool_history = ["aggregate_data"]

    result = compare_operations(expected, tool_history)

    assert result["accuracy"] == 0.0
    assert result["presence"]["describe_data"] == "missing"
    assert result["matched"] == 0


def test_operation_comparison_partial():
    expected = ["rank_dataset", "trend_data"]
    tool_history = ["rank_dataset"]

    result = compare_operations(expected, tool_history)

    assert result["accuracy"] == 0.5
    assert result["presence"]["trend_data"] == "missing"


# ---------------------------------------------------------------------------
# 2. Failed operation detection
# ---------------------------------------------------------------------------


def test_failed_operation_detection():
    expected = ["filter_dataset"]
    tool_history = ["filter_dataset:error"]

    result = compare_operations(expected, tool_history)

    assert result["presence"]["filter_dataset"] == "error"
    assert result["analytical_errors"] == ["filter_dataset"]
    assert result["actual_operations"] == []
    assert result["accuracy"] == 0.0


def test_trend_error_is_distinguished_from_success():
    failed = compare_operations(["trend_data"], ["trend_data:error"])
    ok = compare_operations(["trend_data"], ["trend_data"])

    assert failed["presence"]["trend_data"] == "error"
    assert ok["presence"]["trend_data"] == "success"


# ---------------------------------------------------------------------------
# 3. Parameter comparison
# ---------------------------------------------------------------------------


def _trend_operation(**overrides):
    operation = {
        "name": "trend_data",
        "date_column": "order_date",
        "metric": "revenue",
        "aggregation": "sum",
        "frequency": "month",
        "column": None,
        "columns": None,
        "group_by": None,
        "operator": None,
        "value": None,
        "ascending": False,
        "limit": None,
    }
    operation.update(overrides)
    return operation


def test_parameter_comparison_matches_specified_fields_only():
    expected = {
        "trend_data": {
            "date_column": "order_date",
            "metric": "revenue",
            "aggregation": "sum",
            "frequency": "month",
        }
    }
    actual = [_trend_operation(ascending=True)]

    result = compare_parameters(expected, actual)

    assert result["accuracy"] == 1.0
    assert len(result["correct"]) == 4
    assert result["incorrect"] == []
    assert result["missing"] == []


def test_parameter_comparison_incorrect_value():
    expected = {
        "trend_data": {
            "metric": "profit",
        }
    }
    actual = [_trend_operation(metric="revenue")]

    result = compare_parameters(expected, actual)

    assert result["accuracy"] == 0.0
    assert len(result["incorrect"]) == 1
    assert result["incorrect"][0]["field"] == "metric"
    assert result["incorrect"][0]["expected"] == "profit"
    assert result["incorrect"][0]["actual"] == "revenue"


def test_parameter_comparison_missing_operation_and_field():
    expected = {
        "trend_data": {"metric": "revenue"},
        "rank_dataset": {"column": "profit", "limit": 5},
    }
    actual = [_trend_operation()]

    result = compare_parameters(expected, actual)

    # metric (trend_data) is correct; rank_dataset column+limit are missing
    assert result["accuracy"] == round(1 / 3, 4)
    fields_missing = {
        item["field"] for item in result["missing"]
    }
    assert fields_missing == {"column", "limit"}
    assert any(
        item["operation"] == "rank_dataset"
        for item in result["missing"]
    )


def test_parameter_comparison_unexpected_operation():
    expected = {"aggregate_data": {"metric": "profit"}}
    actual = [
        {
            "name": "rank_dataset",
            "column": "profit",
            "limit": 5,
        }
    ]

    result = compare_parameters(expected, actual)

    assert result["unexpected_operations"] == ["rank_dataset"]
    assert result["accuracy"] == 0.0


def test_parameter_numeric_tolerance_int_vs_float():
    expected = {
        "filter_dataset": {
            "column": "discount",
            "operator": ">=",
            "value": 0.1,
        }
    }
    actual = [
        {
            "name": "filter_dataset",
            "column": "discount",
            "operator": ">=",
            "value": 0.10000000000000002,
        }
    ]

    result = compare_parameters(expected, actual)

    assert result["accuracy"] == 1.0


# ---------------------------------------------------------------------------
# 4. Visualization comparison
# ---------------------------------------------------------------------------


def test_visualization_not_expected_never_fails():
    result = compare_visualization(
        False,
        None,
        plan_visualization=False,
        tool_history=["describe_data"],
        charts=[],
    )

    assert result["accuracy"] == 1.0
    assert result["evaluable"] is True


def test_visualization_not_expected_notes_unexpected_charts():
    result = compare_visualization(
        False,
        None,
        plan_visualization=False,
        tool_history=["describe_data", "create_chart"],
        charts=[{"chart_type": "bar"}],
    )

    assert result["accuracy"] == 1.0
    assert result["notes"]


def test_visualization_expected_all_pass():
    result = compare_visualization(
        True,
        "line",
        plan_visualization=True,
        tool_history=["trend_data", "create_chart"],
        charts=[{"chart_type": "line"}],
    )

    assert result["accuracy"] == 1.0
    assert result["checks"]["requested"] is True
    assert result["checks"]["generated"] is True
    assert result["checks"]["succeeded"] is True
    assert result["checks"]["type_matches"] is True


def test_visualization_expected_missing_chart_fails():
    result = compare_visualization(
        True,
        "line",
        plan_visualization=True,
        tool_history=["trend_data"],
        charts=[],
    )

    # requested passes, generated + succeeded fail
    assert result["accuracy"] == round(1 / 3, 4)
    assert result["checks"]["generated"] is False
    assert result["checks"]["succeeded"] is False


def test_visualization_chart_error_fails():
    result = compare_visualization(
        True,
        "bar",
        plan_visualization=True,
        tool_history=["aggregate_data", "create_chart:error"],
        charts=[],
    )

    assert result["checks"]["succeeded"] is False
    assert result["accuracy"] < 1.0


def test_visualization_chart_type_not_evaluable():
    result = compare_visualization(
        True,
        "line",
        plan_visualization=True,
        tool_history=["trend_data", "create_chart"],
        charts=[{"chart_type": None}],
    )

    assert result["type_evaluable"] is False
    assert result["type_matches"] is None
    # requested + generated + succeeded still evaluable and passing
    assert result["accuracy"] == 1.0
    assert "not guessed" in " ".join(result["notes"])


def test_visualization_wrong_chart_type_fails():
    result = compare_visualization(
        True,
        "line",
        plan_visualization=True,
        tool_history=["trend_data", "create_chart"],
        charts=[{"chart_type": "bar"}],
    )

    assert result["type_matches"] is False
    assert result["accuracy"] == 0.75


# ---------------------------------------------------------------------------
# 5. Execution success
# ---------------------------------------------------------------------------


def test_execution_success_all_green():
    assert execution_success(
        expected_operations=["describe_data"],
        tool_history=["describe_data"],
        final_response_present=True,
        state_error=None,
    )


def test_execution_success_fails_without_final_response():
    assert not execution_success(
        expected_operations=["describe_data"],
        tool_history=["describe_data"],
        final_response_present=False,
        state_error=None,
    )


def test_execution_success_fails_on_tool_error():
    assert not execution_success(
        expected_operations=["filter_dataset"],
        tool_history=["filter_dataset:error"],
        final_response_present=True,
        state_error="Unsupported filter operator: >",
    )


def test_execution_success_fails_on_state_error():
    assert not execution_success(
        expected_operations=["describe_data"],
        tool_history=["describe_data"],
        final_response_present=True,
        state_error="Something went wrong",
    )


def test_execution_success_fails_on_missing_required_op():
    assert not execution_success(
        expected_operations=["rank_dataset", "trend_data"],
        tool_history=["rank_dataset"],
        final_response_present=True,
        state_error=None,
    )


def test_execution_success_valid_plan_alone_is_not_enough():
    assert not execution_success(
        expected_operations=["describe_data"],
        tool_history=[],
        final_response_present=True,
        state_error=None,
    )


# ---------------------------------------------------------------------------
# 6. Task success
# ---------------------------------------------------------------------------


def _passing_visualization():
    return compare_visualization(
        True,
        "line",
        plan_visualization=True,
        tool_history=["trend_data", "create_chart"],
        charts=[{"chart_type": "line"}],
    )


def test_task_success_all_green():
    assert task_success(
        expected_operations=["trend_data"],
        tool_history=["trend_data", "create_chart"],
        final_response_present=True,
        state_error=None,
        parameter_accuracy=1.0,
        expected_visualization=True,
        visualization=_passing_visualization(),
    )


def test_task_success_fails_on_bad_parameters():
    assert not task_success(
        expected_operations=["trend_data"],
        tool_history=["trend_data", "create_chart"],
        final_response_present=True,
        state_error=None,
        parameter_accuracy=0.5,
        expected_visualization=False,
        visualization={"evaluable": True, "accuracy": 1.0},
    )


def test_task_success_fails_on_visualization_failure():
    failed_viz = compare_visualization(
        True,
        "line",
        plan_visualization=True,
        tool_history=["trend_data"],
        charts=[],
    )

    assert not task_success(
        expected_operations=["trend_data"],
        tool_history=["trend_data"],
        final_response_present=True,
        state_error=None,
        parameter_accuracy=1.0,
        expected_visualization=True,
        visualization=failed_viz,
    )


def test_task_success_fails_on_non_evaluable_visualization():
    assert not task_success(
        expected_operations=["trend_data"],
        tool_history=["trend_data"],
        final_response_present=True,
        state_error=None,
        parameter_accuracy=1.0,
        expected_visualization=True,
        visualization={"evaluable": False, "accuracy": None},
    )


def test_task_success_no_visualization_expected():
    assert task_success(
        expected_operations=["describe_data"],
        tool_history=["describe_data"],
        final_response_present=True,
        state_error=None,
        parameter_accuracy=1.0,
        expected_visualization=False,
        visualization={"evaluable": True, "accuracy": 1.0},
    )


# ---------------------------------------------------------------------------
# 7. Error classification
# ---------------------------------------------------------------------------


def test_error_classification_tool_execution_error():
    errors = classify_errors(
        tool_history=["filter_dataset:error"],
        plan_present=True,
        state_error="Unsupported filter operator: >",
    )

    assert len(errors) == 1
    assert errors[0]["type"] == "tool_execution_error"
    assert errors[0]["operation"] == "filter_dataset"
    assert "Unsupported filter operator" in errors[0]["message"]


def test_error_classification_visualization_error():
    errors = classify_errors(
        tool_history=["create_chart:error"],
        plan_present=True,
        state_error="chart failed",
    )

    assert len(errors) == 1
    assert errors[0]["type"] == "visualization_error"


def test_error_classification_planner_error():
    errors = classify_errors(
        tool_history=[],
        plan_present=False,
        state_error=None,
    )

    assert len(errors) == 1
    assert errors[0]["type"] == "planner_error"


def test_error_classification_graph_error():
    errors = classify_errors(
        tool_history=[],
        plan_present=False,
        state_error=None,
        invoke_error=RuntimeError("boom"),
    )

    assert len(errors) == 1
    assert errors[0]["type"] == "graph_error"
    assert errors[0]["message"] == "boom"
    assert errors[0].get("rate_limited") is not True


def test_error_classification_rate_limit_detection():
    errors = classify_errors(
        tool_history=[],
        plan_present=False,
        state_error=None,
        invoke_error=RuntimeError(
            "Error code: 429 - Rate limit reached for model "
            "`openai/gpt-oss-20b` on tokens per day (TPD)"
        ),
    )

    assert len(errors) == 1
    assert errors[0]["type"] == "graph_error"
    assert errors[0]["rate_limited"] is True

    assert not is_rate_limit("some other crash")
    assert is_rate_limit("429 rate_limit_exceeded")


def test_error_classification_multiple():
    errors = classify_errors(
        tool_history=[
            "describe_data",
            "filter_dataset:error",
            "create_chart:error",
        ],
        plan_present=True,
        state_error="last error",
    )

    types = {error["type"] for error in errors}

    assert types == {
        "tool_execution_error",
        "visualization_error",
    }


# ---------------------------------------------------------------------------
# 8. Numeric tolerance + reference calculations
# ---------------------------------------------------------------------------


def test_values_close_numeric_tolerance():
    assert values_close(1.0, 1.0005, 0.001)
    assert not values_close(1.0, 1.002, 0.001)
    assert values_close(0.1, 0.10000000000000002, 1e-9)
    assert values_close(5, 5.0, 1e-9)
    assert not values_close(5, 6, 1e-9)
    assert values_close(None, None, 1e-9)
    assert not values_close(None, 5, 1e-9)


def _sample_df():
    return pd.DataFrame(
        {
            "region": ["East", "West", "East", "West"],
            "category": ["A", "A", "B", "B"],
            "profit": [100.0, 50.0, 25.0, 25.0],
            "revenue": [1000.0, 500.0, 250.0, 250.0],
            "quantity": [10, 5, 5, 5],
            "order_date": [
                "2026-01-15",
                "2026-01-20",
                "2026-02-05",
                "2026-02-10",
            ],
        }
    )


def test_reference_aggregate_calculation():
    df = _sample_df()

    references = compute_references(
        df,
        ["aggregate_data"],
        {
            "aggregate_data": {
                "group_by": "region",
                "metric": "profit",
                "aggregation": "sum",
            }
        },
    )

    assert references["aggregate_data"] == {
        "East": 125.0,
        "West": 75.0,
    }


def test_reference_describe_calculation():
    df = _sample_df()

    references = compute_references(
        df,
        ["describe_data"],
        {"describe_data": {"columns": ["profit"]}},
    )

    assert references["describe_data"]["profit"]["mean"] == 50.0
    assert references["describe_data"]["profit"]["count"] == 4


def test_reference_rank_calculation():
    df = _sample_df()

    references = compute_references(
        df,
        ["rank_dataset"],
        {
            "rank_dataset": {
                "column": "profit",
                "ascending": False,
                "limit": 2,
            }
        },
    )

    values = [row["rank_value"] for row in references["rank_dataset"]]

    assert values == [100.0, 50.0]


def test_reference_trend_calculation():
    df = _sample_df()

    references = compute_references(
        df,
        ["trend_data"],
        {
            "trend_data": {
                "date_column": "order_date",
                "metric": "revenue",
                "aggregation": "sum",
                "frequency": "month",
            }
        },
    )

    assert references["trend_data"]["2026-01-01T00:00:00"] == 1500.0
    assert references["trend_data"]["2026-02-01T00:00:00"] == 500.0


def test_numeric_comparison_correct():
    df = _sample_df()

    references = compute_references(
        df,
        ["aggregate_data"],
        {
            "aggregate_data": {
                "group_by": "region",
                "metric": "profit",
                "aggregation": "sum",
            }
        },
    )

    result = compare_numeric(
        references=references,
        successful_operations=["aggregate_data"],
        analytics_results=[
            {
                "operation": "aggregation",
                "data": [
                    {"region": "East", "profit": 125.0},
                    {"region": "West", "profit": 75.0},
                ],
                "columns": ["region", "profit"],
            }
        ],
        tolerance=0.01,
    )

    assert result["status"] == "correct"


def test_numeric_comparison_incorrect():
    df = _sample_df()

    references = compute_references(
        df,
        ["aggregate_data"],
        {
            "aggregate_data": {
                "group_by": "region",
                "metric": "profit",
                "aggregation": "sum",
            }
        },
    )

    result = compare_numeric(
        references=references,
        successful_operations=["aggregate_data"],
        analytics_results=[
            {
                "operation": "aggregation",
                "data": [
                    {"region": "East", "profit": 999.0},
                    {"region": "West", "profit": 75.0},
                ],
                "columns": ["region", "profit"],
            }
        ],
        tolerance=0.01,
    )

    assert result["status"] == "incorrect"
    assert result["comparisons"][0]["mismatches"]


def test_numeric_comparison_not_evaluable_for_failed_op():
    df = _sample_df()

    references = compute_references(
        df,
        ["filter_dataset"],
        {
            "filter_dataset": {
                "column": "profit",
                "operator": ">",
                "value": 5000,
            }
        },
    )

    result = compare_numeric(
        references=references,
        successful_operations=[],
        analytics_results=[],
        tolerance=0.01,
    )

    assert result["status"] == "not_evaluable"
    assert result["comparisons"][0]["reason"]


# ---------------------------------------------------------------------------
# 9. Aggregate metric calculation
# ---------------------------------------------------------------------------


def _synthetic_case_result(
    case_id="c1",
    category="describe_data",
    passed=True,
    operation_accuracy=1.0,
    parameter_accuracy=1.0,
    visualization_accuracy=None,
    expected_visualization=False,
    execution_success=True,
    numeric_correctness="not_evaluable",
    errors=None,
):
    return {
        "case_id": case_id,
        "category": category,
        "passed": passed,
        "operation_accuracy": operation_accuracy,
        "parameter_accuracy": parameter_accuracy,
        "visualization_accuracy": visualization_accuracy,
        "expected_visualization": expected_visualization,
        "execution_success": execution_success,
        "numeric_correctness": numeric_correctness,
        "errors": errors or [],
    }


def test_aggregate_metrics_calculation():
    results = [
        _synthetic_case_result(
            case_id="a",
            passed=True,
            operation_accuracy=1.0,
            parameter_accuracy=1.0,
            execution_success=True,
            numeric_correctness=True,
        ),
        _synthetic_case_result(
            case_id="b",
            passed=True,
            operation_accuracy=0.5,
            parameter_accuracy=0.75,
            execution_success=True,
            numeric_correctness=False,
        ),
        _synthetic_case_result(
            case_id="c",
            passed=False,
            operation_accuracy=0.0,
            parameter_accuracy=0.0,
            execution_success=False,
            errors=[{"type": "tool_execution_error"}],
        ),
    ]

    metrics = aggregate_metrics(results)

    assert metrics["total_cases"] == 3
    assert metrics["passed_cases"] == 2
    assert metrics["failed_cases"] == 1
    assert metrics["task_success_rate"] == round(2 / 3, 4)
    assert metrics["operation_accuracy"] == round((1.0 + 0.5 + 0.0) / 3, 4)
    assert metrics["parameter_accuracy"] == round((1.0 + 0.75 + 0.0) / 3, 4)
    assert metrics["execution_success_rate"] == round(2 / 3, 4)
    assert metrics["numeric_evaluable_cases"] == 2
    assert metrics["numeric_correct_cases"] == 1
    assert metrics["error_count"] == 1
    assert metrics["rate_limited_cases"] == 0
    assert metrics["code_failure_cases"] == 1


def test_aggregate_metrics_rate_limited_breakdown():
    results = [
        _synthetic_case_result(
            case_id="rl",
            passed=False,
            errors=[
                {
                    "type": "graph_error",
                    "rate_limited": True,
                }
            ],
        ),
        _synthetic_case_result(
            case_id="code",
            passed=False,
            errors=[{"type": "tool_execution_error"}],
        ),
        _synthetic_case_result(case_id="ok", passed=True),
    ]

    metrics = aggregate_metrics(results)

    assert metrics["rate_limited_cases"] == 1
    assert metrics["code_failure_cases"] == 1


def test_aggregate_visualization_accuracy_over_expected_cases_only():
    results = [
        _synthetic_case_result(
            case_id="viz_ok",
            expected_visualization=True,
            visualization_accuracy=1.0,
        ),
        _synthetic_case_result(
            case_id="viz_bad",
            expected_visualization=True,
            visualization_accuracy=0.5,
        ),
        _synthetic_case_result(case_id="no_viz"),
    ]

    metrics = aggregate_metrics(results)

    assert metrics["visualization_accuracy"] == 0.75
    assert metrics["visualization_evaluable_cases"] == 2


# ---------------------------------------------------------------------------
# 10. Category metric calculation
# ---------------------------------------------------------------------------


def test_category_metrics_calculation():
    results = [
        _synthetic_case_result(
            case_id="d1", category="describe_data", passed=True
        ),
        _synthetic_case_result(
            case_id="d2", category="describe_data", passed=True
        ),
        _synthetic_case_result(
            case_id="d3", category="describe_data", passed=False
        ),
        _synthetic_case_result(
            case_id="f1", category="filter_dataset", passed=False
        ),
    ]

    metrics = category_metrics(results)

    assert metrics["describe_data"]["total"] == 3
    assert metrics["describe_data"]["passed"] == 2
    assert metrics["describe_data"]["failed"] == 1
    assert metrics["describe_data"]["task_success_rate"] == round(2 / 3, 4)

    assert metrics["filter_dataset"]["total"] == 1
    assert metrics["filter_dataset"]["task_success_rate"] == 0.0


def test_failures_by_category():
    results = [
        _synthetic_case_result(
            case_id="d3", category="describe_data", passed=False
        ),
        _synthetic_case_result(
            case_id="f1", category="filter_dataset", passed=False
        ),
        _synthetic_case_result(
            case_id="f2", category="filter_dataset", passed=False
        ),
        _synthetic_case_result(
            case_id="ok", category="describe_data", passed=True
        ),
    ]

    failures = failures_by_category(results)

    assert failures["filter_dataset"]["failed"] == 2
    assert failures["filter_dataset"]["case_ids"] == ["f1", "f2"]
    assert failures["describe_data"]["case_ids"] == ["d3"]


# ---------------------------------------------------------------------------
# 11. Failed-case isolation
# ---------------------------------------------------------------------------


def _make_case(case_id):
    return {
        "case_id": case_id,
        "category": "describe_data",
        "question": f"Question {case_id}",
        "dataset_id": "synthetic-dataset",
        "expected_operations": ["describe_data"],
        "expected_parameters": {
            "describe_data": {"columns": ["profit"]}
        },
        "expected_visualization": False,
        "expected_chart_type": None,
        "numeric_tolerance": 0.001,
    }


def _ok_executor(case):
    return {
        "plan": {
            "operations": [
                {
                    "name": "describe_data",
                    "columns": ["profit"],
                }
            ],
            "visualization": False,
            "chart_type": None,
        },
        "tool_history": ["describe_data"],
        "analytics_results": [
            {
                "operation": "descriptive_statistics",
                "data": [
                    {
                        "column": "profit",
                        "count": 4,
                        "mean": 50.0,
                        "median": 37.5,
                        "min": 25.0,
                        "max": 100.0,
                        "std": 35.36,
                    }
                ],
                "columns": [
                    "column",
                    "count",
                    "mean",
                    "median",
                    "min",
                    "max",
                    "std",
                ],
            }
        ],
        "charts": [],
        "final_response": "The average profit is 50.0.",
        "error": None,
    }


def test_failed_case_isolation():
    """A failing case must not terminate the evaluation run."""

    calls = []

    def flaky_executor(case):
        calls.append(case["case_id"])
        if case["case_id"] == "case-2":
            raise RuntimeError("planner exploded")
        return _ok_executor(case)

    cases = [_make_case("case-1"), _make_case("case-2"), _make_case("case-3")]

    report = run_evaluation(
        cases=cases,
        executor=flaky_executor,
        dataset_loader=lambda dataset_id: _sample_df(),
        write_reports=False,
    )

    results = report["case_results"]

    assert len(results) == 3
    assert calls == ["case-1", "case-2", "case-3"]

    assert results[0]["case_id"] == "case-1"
    assert results[0]["passed"] is True
    assert results[0]["errors"] == []

    assert results[1]["case_id"] == "case-2"
    assert results[1]["passed"] is False
    assert results[1]["errors"][0]["type"] == "graph_error"

    assert results[2]["case_id"] == "case-3"
    assert results[2]["passed"] is True


def test_evaluation_error_isolation():
    """An evaluator crash must also be contained per-case."""

    def exploding_executor(case):
        # Returns a dict but in a shape that crashes the evaluator:
        # tool_history is None which compare functions handle, so instead
        # raise directly from within evaluate_case via bad plan shape.
        if case["case_id"] == "bad":
            return {"plan": "not-a-dict", "tool_history": None}
        return _ok_executor(case)

    cases = [_make_case("bad"), _make_case("good")]

    report = run_evaluation(
        cases=cases,
        executor=exploding_executor,
        dataset_loader=lambda dataset_id: _sample_df(),
        write_reports=False,
    )

    results = report["case_results"]

    assert len(results) == 2
    assert results[0]["errors"][0]["type"] == "evaluation_error"
    assert results[1]["passed"] is True


def test_known_issues_detected_from_filter_failures():
    """The filter contract mismatch must be exposed in the report."""

    def filter_failing_executor(case):
        return {
            "plan": {
                "operations": [
                    {
                        "name": "filter_dataset",
                        "column": "profit",
                        "operator": ">",
                        "value": 5000,
                    }
                ],
                "visualization": False,
                "chart_type": None,
            },
            "tool_history": ["filter_dataset:error"],
            "analytics_results": [],
            "charts": [],
            "final_response": "I could not filter the data.",
            "error": "Unsupported filter operator: >",
        }

    case = _make_case("filter-1")
    case["category"] = "filter_dataset"
    case["expected_operations"] = ["filter_dataset"]
    case["expected_parameters"] = {
        "filter_dataset": {
            "column": "profit",
            "operator": ">",
            "value": 5000,
        }
    }

    report = run_evaluation(
        cases=[case],
        executor=filter_failing_executor,
        dataset_loader=lambda dataset_id: _sample_df(),
        write_reports=False,
    )

    issue = report["known_issues"][0]

    assert issue["issue"] == "Filter operator contract mismatch"
    assert issue["affected_cases"] == ["filter-1"]
    assert report["case_results"][0]["passed"] is False
    assert report["case_results"][0]["execution_success"] is False
