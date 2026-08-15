"""
Nexlytics Phase 2 - deterministic evaluation runner.

Executes the REAL analyst graph against the golden cases in cases.json and
compares the actual execution deterministically against the expected
operations/parameters/visualization. No LLM is used to judge correctness.

Run with:

    uv run python -m backend.evaluation.runner

The runner never becomes part of the production request path. The graph is
imported lazily inside the default executor so importing this module has no
side effects (unit tests rely on that).
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from .deterministic import (
    ANALYTICAL_OPERATIONS,
    VISUALIZATION_OPERATION,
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
)

CASES_PATH = Path(__file__).parent / "cases.json"
REPORTS_DIR = Path(__file__).parent / "reports"
PROGRESS_PATH = REPORTS_DIR / "progress.jsonl"

DATASET_ID = "6c863711-8091-4af4-9c9e-f108b0650989"

DEFAULT_MODEL = "openai/gpt-oss-20b"


# ---------------------------------------------------------------------------
# Real execution hooks (imported lazily)
# ---------------------------------------------------------------------------


def default_executor(case: dict[str, Any]) -> dict[str, Any]:
    """Invoke the REAL LangGraph analyst graph (no mocking)."""

    from ..app.llm.graph.graph import analyst_graph

    return analyst_graph.invoke(
        {
            "dataset_id": case["dataset_id"],
            "user_query": case["question"],
        }
    )


def default_dataset_loader(dataset_id: str) -> pd.DataFrame:
    """Load the real dataset from disk for independent reference calcs."""

    from ..app.services.profiling_service import profiling_service

    df, _ = profiling_service.load_dataset(dataset_id)

    return df


RATE_LIMIT_RETRIES = int(
    os.getenv("EVAL_RATE_LIMIT_RETRIES", "30")
)

RATE_LIMIT_BACKOFF = float(
    os.getenv("EVAL_RATE_LIMIT_BACKOFF", "20")
)


def retrying_executor(
    case: dict[str, Any],
    *,
    max_retries: int = RATE_LIMIT_RETRIES,
    backoff: float = RATE_LIMIT_BACKOFF,
) -> dict[str, Any]:
    """Execute the real graph, retrying transient provider rate limits.

    Rate-limit errors (HTTP 429) are transient external failures; waiting
    and retrying is the correct behavior for an evaluation run. Any other
    exception propagates immediately so it can be recorded honestly.
    """

    attempt = 0

    while True:
        try:
            return default_executor(case)
        except Exception as exc:  # noqa: BLE001 - classify below
            if is_rate_limit(str(exc)) and attempt < max_retries:
                attempt += 1
                print(
                    f"    rate limited, retrying in {backoff:.0f}s "
                    f"(attempt {attempt}/{max_retries})",
                    flush=True,
                )
                time.sleep(backoff)
                continue
            raise


# ---------------------------------------------------------------------------
# State extraction
# ---------------------------------------------------------------------------


def _to_dict(value: Any) -> Any:
    if value is None:
        return None
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if isinstance(value, dict):
        return value
    if isinstance(value, list):
        return [_to_dict(item) for item in value]
    return value


def _chart_summary(chart: Any) -> dict[str, Any]:
    chart_dict = _to_dict(chart) or {}

    figure = chart_dict.get("figure", {}) or {}
    traces = figure.get("data", []) or []

    return {
        "chart_type": chart_dict.get("chart_type"),
        "metadata": chart_dict.get("metadata", {}) or {},
        "figure_summary": {
            "has_figure": bool(figure),
            "trace_count": len(traces),
            "trace_types": [
                trace.get("type") for trace in traces if isinstance(trace, dict)
            ],
            "points": sum(
                len(trace.get("y", [])) if isinstance(trace, dict) else 0
                for trace in traces
            ),
        },
    }


def extract_actual_state(result: dict[str, Any] | None) -> dict[str, Any]:
    """Extract a JSON-friendly view of the final graph state."""

    if result is None:
        return {
            "plan": None,
            "tool_history": [],
            "analytics_results": [],
            "charts": [],
            "final_response": None,
            "error": None,
        }

    plan = _to_dict(result.get("plan"))
    tool_history = list(result.get("tool_history") or [])
    analytics_results = [
        _to_dict(item)
        for item in (result.get("analytics_results") or [])
    ]
    charts = [
        _chart_summary(item)
        for item in (result.get("charts") or [])
    ]

    return {
        "plan": plan,
        "tool_history": tool_history,
        "analytics_results": analytics_results,
        "charts": charts,
        "final_response": result.get("final_response"),
        "error": result.get("error"),
    }


# ---------------------------------------------------------------------------
# Single-case evaluation
# ---------------------------------------------------------------------------


def evaluate_case(
    case: dict[str, Any],
    executor: Callable[[dict[str, Any]], dict[str, Any]],
    dataset_loader: Callable[[str], pd.DataFrame],
) -> dict[str, Any]:
    """Evaluate one golden case and produce a structured case result."""

    case_id = case.get("case_id", "unknown")
    category = case.get("category", "unknown")
    question = case.get("question", "")
    expected_operations = list(case.get("expected_operations", []) or [])
    expected_parameters = case.get("expected_parameters", {}) or {}
    expected_visualization = bool(case.get("expected_visualization", False))
    expected_chart_type = case.get("expected_chart_type")
    tolerance = float(case.get("numeric_tolerance", 0.01))

    invoke_error = None
    raw_result = None

    try:
        raw_result = executor(case)
    except Exception as exc:  # noqa: BLE001 - recorded, evaluation continues
        invoke_error = exc

    state = extract_actual_state(raw_result)

    plan = state["plan"]
    tool_history = state["tool_history"]
    analytics_results = state["analytics_results"]
    charts = state["charts"]
    final_response = state["final_response"]
    state_error = state["error"]

    plan_operations = (plan or {}).get("operations", []) if plan else []

    operations = compare_operations(
        expected_operations,
        tool_history,
    )

    parameters = compare_parameters(
        expected_parameters,
        plan_operations,
    )

    visualization = compare_visualization(
        expected_visualization,
        expected_chart_type,
        plan_visualization=bool((plan or {}).get("visualization", False)),
        tool_history=tool_history,
        charts=charts,
    )

    final_response_present = bool(
        final_response and str(final_response).strip()
    )

    success = execution_success(
        expected_operations=expected_operations,
        tool_history=tool_history,
        final_response_present=final_response_present,
        state_error=state_error,
    )

    task_ok = task_success(
        expected_operations=expected_operations,
        tool_history=tool_history,
        final_response_present=final_response_present,
        state_error=state_error,
        parameter_accuracy=parameters["accuracy"],
        expected_visualization=expected_visualization,
        visualization=visualization,
    )

    errors = classify_errors(
        tool_history=tool_history,
        plan_present=plan is not None,
        state_error=state_error,
        invoke_error=invoke_error,
    )

    numeric = _evaluate_numeric(
        case=case,
        expected_operations=expected_operations,
        expected_parameters=expected_parameters,
        tolerance=tolerance,
        tool_history=tool_history,
        analytics_results=analytics_results,
        dataset_loader=dataset_loader,
        skip=invoke_error is not None,
    )

    actual_parameters = {
        operation.get("name"): operation
        for operation in plan_operations
    }

    return {
        "case_id": case_id,
        "category": category,
        "question": question,

        "passed": task_ok,

        "operation_accuracy": operations["accuracy"],
        "parameter_accuracy": parameters["accuracy"],
        "visualization_accuracy": visualization["accuracy"],
        "visualization_evaluable": visualization["evaluable"],

        "execution_success": success,
        "task_success": task_ok,

        "numeric_correctness": numeric["status"],
        "numeric_detail": numeric,

        "expected_operations": expected_operations,
        "actual_operations": operations["actual_operations"],
        "operation_presence": operations["presence"],
        "operation_errors": operations["analytical_errors"],

        "expected_visualization": expected_visualization,
        "expected_chart_type": expected_chart_type,
        "visualization_checks": visualization["checks"],
        "visualization_notes": visualization["notes"],

        "expected_parameters": expected_parameters,
        "actual_parameters": actual_parameters,
        "parameter_correct": parameters["correct"],
        "parameter_incorrect": parameters["incorrect"],
        "parameter_missing": parameters["missing"],
        "unexpected_operations": parameters["unexpected_operations"],

        "final_response_present": final_response_present,
        "final_response": final_response,

        "tool_history": tool_history,
        "state_error": state_error,
        "errors": errors,
    }


def _evaluate_numeric(
    *,
    case: dict[str, Any],
    expected_operations: list[str],
    expected_parameters: dict[str, Any],
    tolerance: float,
    tool_history: list[str],
    analytics_results: list[dict[str, Any]],
    dataset_loader: Callable[[str], pd.DataFrame],
    skip: bool,
) -> dict[str, Any]:
    """Metric 7 - independently verify numeric results where possible."""

    if skip:
        return {
            "status": "not_evaluable",
            "reason": "graph invocation failed; nothing to verify",
            "comparisons": [],
        }

    if not expected_operations:
        return {
            "status": "not_evaluable",
            "reason": "no expected operations to verify",
            "comparisons": [],
        }

    try:
        df = dataset_loader(case["dataset_id"])
    except Exception as exc:  # noqa: BLE001 - recorded, not swallowed
        return {
            "status": "not_evaluable",
            "reason": f"dataset could not be loaded for reference: {exc}",
            "comparisons": [],
        }

    references = compute_references(
        df,
        expected_operations,
        expected_parameters,
    )

    successful_operations = [
        name
        for name in tool_history
        if name in ANALYTICAL_OPERATIONS
    ]

    return compare_numeric(
        references=references,
        successful_operations=successful_operations,
        analytics_results=analytics_results,
        tolerance=tolerance,
    )


def _evaluation_error_result(
    case: dict[str, Any],
    exc: BaseException,
) -> dict[str, Any]:
    """Structured case result when the evaluator itself crashes."""

    return {
        "case_id": case.get("case_id", "unknown"),
        "category": case.get("category", "unknown"),
        "question": case.get("question", ""),

        "passed": False,

        "operation_accuracy": 0.0,
        "parameter_accuracy": 0.0,
        "visualization_accuracy": None,
        "visualization_evaluable": False,

        "execution_success": False,
        "task_success": False,

        "numeric_correctness": "not_evaluable",
        "numeric_detail": {
            "status": "not_evaluable",
            "reason": "evaluation crashed: " + str(exc),
            "comparisons": [],
        },

        "expected_operations": list(case.get("expected_operations", []) or []),
        "actual_operations": [],
        "operation_presence": {},

        "expected_visualization": bool(
            case.get("expected_visualization", False)
        ),
        "expected_chart_type": case.get("expected_chart_type"),

        "expected_parameters": case.get("expected_parameters", {}) or {},
        "actual_parameters": {},

        "final_response_present": False,

        "tool_history": [],
        "state_error": None,
        "errors": [
            {
                "type": "evaluation_error",
                "message": str(exc),
            }
        ],
    }


# ---------------------------------------------------------------------------
# Orchestration + report building
# ---------------------------------------------------------------------------


def load_cases(path: Path = CASES_PATH) -> tuple[list[dict[str, Any]], str]:
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    return list(data.get("cases", [])), data.get("dataset_id", "")


def detect_known_issues(
    case_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Expose the known filter operator contract mismatch, data-driven."""

    affected: list[str] = []

    for case in case_results:
        for error in case.get("errors", []):
            if (
                error.get("type") == "tool_execution_error"
                and error.get("operation") == "filter_dataset"
            ):
                affected.append(case.get("case_id"))

    return [
        {
            "issue": "Filter operator contract mismatch",
            "affected_cases": sorted(set(affected)),
            "details": (
                "The planner emits symbolic filter operators (>, >=, <, <=, "
                "==, !=) while backend/app/analytics/filtering.py accepts "
                "textual operator names (eq, neq, gt, gte, lt, lte, "
                "contains). Filter cases therefore fail at execution time "
                "with 'Unsupported filter operator: <op>'. This is recorded "
                "as a real execution failure and is intentionally NOT fixed "
                "in Phase 2; the production contract will be fixed "
                "separately after the evaluation baseline is established."
            ),
        }
    ]


def build_report(
    cases: list[dict[str, Any]],
    case_results: list[dict[str, Any]],
    dataset_id: str,
    timestamp: str,
) -> dict[str, Any]:
    aggregate = aggregate_metrics(case_results)

    notes: list[str] = []

    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL)

    if model != DEFAULT_MODEL:
        notes.append(
            f"This run used GROQ_MODEL={model} (process-local env override) "
            f"instead of the default {DEFAULT_MODEL}, because the default "
            "model's daily token quota was exhausted. The report is a "
            "genuine measurement of the real graph on that model; re-run "
            "without the override for a baseline on the default model."
        )

    if aggregate.get("rate_limited_cases"):
        notes.append(
            f"{aggregate['rate_limited_cases']} of "
            f"{aggregate['total_cases']} cases could not execute because "
            "the external LLM provider (Groq) returned HTTP 429 rate-limit "
            "errors (daily token quota exhausted). These are recorded as "
            "graph_error failures with rate_limited=true and are NOT code "
            "or test failures. Re-run after the quota resets for a clean "
            "baseline."
        )

    return {
        "timestamp": timestamp,
        "dataset_id": dataset_id,
        "model": os.getenv("GROQ_MODEL", DEFAULT_MODEL),
        "total_cases": len(case_results),
        "aggregate_metrics": aggregate,
        "category_metrics": category_metrics(case_results),
        "failures_by_category": failures_by_category(case_results),
        "known_issues": detect_known_issues(case_results),
        "evaluation_notes": notes,
        "case_results": case_results,
    }


def save_reports(
    report: dict[str, Any],
    reports_dir: Path = REPORTS_DIR,
) -> list[Path]:
    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = report["timestamp"]
    timestamped = (
        reports_dir
        / f"evaluation_{timestamp.replace(':', '').replace('-', '')}.json"
    )
    latest = reports_dir / "latest.json"

    payload = json.dumps(report, indent=2, default=_json_default)

    timestamped.write_text(payload, encoding="utf-8")
    latest.write_text(payload, encoding="utf-8")

    return [latest, timestamped]


def _json_default(value: Any) -> Any:
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (pd.Timestamp, datetime.datetime, datetime.date)):
        return value.isoformat()
    return str(value)


def _load_progress(progress_path: Path) -> dict[str, dict[str, Any]]:
    """Load previously completed case results (case_id -> result)."""

    if not progress_path.exists():
        return {}

    completed: dict[str, dict[str, Any]] = {}

    for line in progress_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        completed[entry.get("case_id")] = entry

    return completed


def _is_rate_limited_result(case_result: dict[str, Any]) -> bool:
    """True when a cached result failed only because of provider rate limits."""

    return any(
        error.get("rate_limited")
        for error in case_result.get("errors", [])
    )


def _append_progress(
    case_result: dict[str, Any],
    progress_path: Path,
) -> None:
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    with open(progress_path, "a", encoding="utf-8") as file:
        file.write(
            json.dumps(case_result, default=_json_default) + "\n"
        )


def run_evaluation(
    cases: list[dict[str, Any]],
    executor: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    dataset_loader: Callable[[str], pd.DataFrame] | None = None,
    write_reports: bool = True,
    reports_dir: Path = REPORTS_DIR,
    dataset_id: str = DATASET_ID,
    progress_path: Path | None = None,
    resume: bool = True,
) -> dict[str, Any]:
    """Run all cases. One failed case never terminates the run.

    When progress_path is provided, completed case results are persisted
    after every case and skipped on resume, so an interrupted run (e.g. a
    network timeout) can continue without re-executing the real graph.
    """

    executor = executor or retrying_executor
    dataset_loader = dataset_loader or default_dataset_loader

    progress_path = progress_path or reports_dir / "progress.jsonl"

    completed = _load_progress(progress_path) if resume else {}

    case_results: list[dict[str, Any]] = []

    for index, case in enumerate(cases):
        case_id = case.get("case_id", "unknown")

        cached = completed.get(case_id)

        if resume and cached and not _is_rate_limited_result(cached):
            case_result = cached
            print(
                f"[{index + 1}/{len(cases)}] {case_id} "
                "(cached)",
                flush=True,
            )
        else:
            print(
                f"[{index + 1}/{len(cases)}] {case_id} running...",
                flush=True,
            )
            try:
                case_result = evaluate_case(
                    case,
                    executor=executor,
                    dataset_loader=dataset_loader,
                )
            except Exception as exc:  # noqa: BLE001 - isolation guarantee
                case_result = _evaluation_error_result(case, exc)

            if write_reports:
                _append_progress(case_result, progress_path)

            print(
                f"[{index + 1}/{len(cases)}] {case_id} done "
                f"passed={case_result.get('passed')}",
                flush=True,
            )

        case_results.append(case_result)

    report = build_report(
        cases=cases,
        case_results=case_results,
        dataset_id=dataset_id,
        timestamp=datetime.datetime.now().isoformat(timespec="seconds"),
    )

    if write_reports:
        save_reports(report, reports_dir=reports_dir)

    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _format_percent(value: float | None) -> str:
    if value is None:
        return "  N/A"
    return f"{value * 100:6.2f}%"


def print_summary(report: dict[str, Any]) -> None:
    aggregate = report["aggregate_metrics"]
    categories = report["category_metrics"]
    known_issues = report["known_issues"]

    print("=" * 58)
    print("NEXLYTICS DETERMINISTIC EVALUATION")
    print("=" * 58)

    print(f"Cases:                 {aggregate['total_cases']}")
    print(f"Passed:                {aggregate['passed_cases']}")
    print(f"Failed:                {aggregate['failed_cases']}")
    print()
    print(
        f"Task Success:          "
        f"{_format_percent(aggregate['task_success_rate'])}"
    )
    print(
        f"Operation Accuracy:    "
        f"{_format_percent(aggregate['operation_accuracy'])}"
    )
    print(
        f"Parameter Accuracy:    "
        f"{_format_percent(aggregate['parameter_accuracy'])}"
    )
    print(
        f"Visualization Accuracy "
        f"{_format_percent(aggregate['visualization_accuracy'])}"
    )
    print(
        f"Execution Success:     "
        f"{_format_percent(aggregate['execution_success_rate'])}"
    )
    if aggregate.get("rate_limited_cases"):
        print(
            f"Rate-limited (external): {aggregate['rate_limited_cases']}"
        )
    print()

    print("By category:")
    for category, metrics in categories.items():
        print(
            f"{category:<20} {metrics['passed']}/{metrics['total']}"
        )

    print()
    print("Known issues:")
    for issue in known_issues:
        print(f"- {issue['issue']}")

    print("=" * 58)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Nexlytics deterministic evaluation runner."
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="ignore existing progress and re-run every case",
    )
    args = parser.parse_args()

    cases, dataset_id = load_cases()

    print(
        f"Loading {len(cases)} golden cases "
        f"for dataset {dataset_id}..."
    )

    report = run_evaluation(
        cases=cases,
        dataset_id=dataset_id,
        resume=not args.no_resume,
    )

    print_summary(report)

    print()
    print(
        f"Report written to "
        f"{REPORTS_DIR / 'latest.json'}"
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
