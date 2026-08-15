"""
Deterministic evaluation logic for Nexlytics Phase 2.

This module contains ONLY deterministic, pure comparison functions.

It never:
- calls an LLM
- invokes the analyst graph
- fabricates reference answers

Reference numeric values are recomputed independently from the raw dataset
plus the case's expected_parameters using plain pandas operations. The
agent's output is never used as ground truth.

The module is intentionally free of imports from the production graph so it
can be unit-tested with synthetic dictionaries.
"""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ANALYTICAL_OPERATIONS = frozenset(
    {
        "describe_data",
        "aggregate_data",
        "filter_dataset",
        "rank_dataset",
        "trend_data",
    }
)

VISUALIZATION_OPERATION = "create_chart"

# Expected parameter field -> actual plan field name. Both use the same names
# in this project, kept here so a future rename stays explicit.
PARAMETER_FIELD_MAP = {
    "column": "column",
    "columns": "columns",
    "metric": "metric",
    "group_by": "group_by",
    "operator": "operator",
    "value": "value",
    "ascending": "ascending",
    "limit": "limit",
    "date_column": "date_column",
    "aggregation": "aggregation",
    "frequency": "frequency",
}

PERIOD_CODE = {
    "day": "D",
    "week": "W",
    "month": "M",
    "quarter": "Q",
    "year": "Y",
}


# ---------------------------------------------------------------------------
# Value comparison helpers
# ---------------------------------------------------------------------------


def values_close(a: Any, b: Any, tolerance: float) -> bool:
    """Deterministic comparison honoring a numeric tolerance.

    - None matches only None.
    - bools are compared exactly (bool is an int subclass).
    - Numbers are compared with math.isclose using both rel_tol and abs_tol.
    - Everything else uses exact equality.
    """

    if a is None or b is None:
        return a is b

    if isinstance(a, bool) or isinstance(b, bool):
        return a is b

    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(
            float(a),
            float(b),
            rel_tol=tolerance,
            abs_tol=tolerance,
        )

    return a == b


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Metric 1 + 2 - operation accuracy / presence
# ---------------------------------------------------------------------------


def operation_statuses(tool_history: list[str]) -> dict[str, str]:
    """Map tool-history entries to {operation: 'success'|'error'}.

    "filter_dataset:error" -> {"filter_dataset": "error"}
    "filter_dataset"       -> {"filter_dataset": "success"}

    create_chart is kept in the map; callers decide how to treat it.
    """

    statuses: dict[str, str] = {}

    for entry in tool_history or []:
        if entry.endswith(":error"):
            statuses[entry[: -len(":error")]] = "error"
        else:
            statuses[entry] = "success"

    return statuses


def compare_operations(
    expected_operations: list[str],
    tool_history: list[str],
) -> dict[str, Any]:
    """Metric 1 (accuracy) and Metric 2 (presence) for analytical operations.

    create_chart is NOT treated as an analytical operation, so it neither
    helps nor hurts operation accuracy.
    """

    statuses = operation_statuses(tool_history)

    presence: dict[str, str] = {}
    matched = 0

    for operation in expected_operations:
        status = statuses.get(operation, "missing")
        presence[operation] = status
        if status == "success":
            matched += 1

    actual_operations = [
        name
        for name, status in statuses.items()
        if name in ANALYTICAL_OPERATIONS and status == "success"
    ]

    accuracy = (
        matched / len(expected_operations)
        if expected_operations
        else 1.0
    )

    return {
        "accuracy": round(accuracy, 4),
        "presence": presence,
        "matched": matched,
        "expected_count": len(expected_operations),
        "actual_operations": actual_operations,
        "analytical_errors": [
            name
            for name, status in statuses.items()
            if name in ANALYTICAL_OPERATIONS and status == "error"
        ],
    }


# ---------------------------------------------------------------------------
# Metric 3 - parameter accuracy
# ---------------------------------------------------------------------------


def compare_parameters(
    expected_parameters: dict[str, dict[str, Any]],
    actual_operations: list[dict[str, Any]],
    tolerance: float = 1e-9,
) -> dict[str, Any]:
    """Compare expected parameters against the actual plan operations.

    Only fields explicitly specified in expected_parameters are compared.
    Irrelevant default fields (e.g. ascending=False) are never penalized.
    """

    actual_by_name = {
        operation.get("name"): operation
        for operation in (actual_operations or [])
    }

    correct: list[dict[str, Any]] = []
    incorrect: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []

    expected_field_count = 0

    for operation_name, expected_fields in (expected_parameters or {}).items():
        actual = actual_by_name.get(operation_name)

        for field, expected_value in (expected_fields or {}).items():
            expected_field_count += 1

            actual_field = PARAMETER_FIELD_MAP.get(field, field)

            if actual is None:
                missing.append(
                    {
                        "operation": operation_name,
                        "field": field,
                        "reason": "operation missing from plan",
                    }
                )
                continue

            if actual_field not in actual or actual[actual_field] is None:
                missing.append(
                    {
                        "operation": operation_name,
                        "field": field,
                        "reason": "field not emitted by planner",
                    }
                )
                continue

            if values_close(
                actual[actual_field],
                expected_value,
                tolerance,
            ):
                correct.append(
                    {
                        "operation": operation_name,
                        "field": field,
                        "expected": expected_value,
                        "actual": actual[actual_field],
                    }
                )
            else:
                incorrect.append(
                    {
                        "operation": operation_name,
                        "field": field,
                        "expected": expected_value,
                        "actual": actual[actual_field],
                    }
                )

    unexpected_operations = [
        name
        for name in actual_by_name
        if name not in (expected_parameters or {})
    ]

    accuracy = (
        len(correct) / expected_field_count
        if expected_field_count
        else 1.0
    )

    return {
        "accuracy": round(accuracy, 4),
        "correct": correct,
        "incorrect": incorrect,
        "missing": missing,
        "unexpected_operations": unexpected_operations,
    }


# ---------------------------------------------------------------------------
# Metric 4 - visualization accuracy
# ---------------------------------------------------------------------------


def compare_visualization(
    expected_visualization: bool,
    expected_chart_type: str | None,
    *,
    plan_visualization: bool,
    tool_history: list[str],
    charts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare visualization expectations against actual state.

    expected_visualization=False never fails merely because no chart exists.

    expected_visualization=True checks: requested, generated, succeeded and
    chart type. Chart type is only evaluated when the state exposes enough
    information; otherwise it is reported as not_evaluable (never guessed).
    """

    notes: list[str] = []
    checks: dict[str, Any] = {}

    if not expected_visualization:
        if charts:
            notes.append(
                "charts present although visualization was not expected"
            )
        return {
            "accuracy": 1.0,
            "evaluable": True,
            "checks": {
                "requested": True,
                "generated": True,
                "succeeded": True,
            },
            "type_evaluable": False,
            "type_matches": None,
            "notes": notes,
        }

    checks["requested"] = bool(plan_visualization)
    checks["generated"] = VISUALIZATION_OPERATION in (tool_history or [])
    checks["succeeded"] = (
        f"{VISUALIZATION_OPERATION}:error" not in (tool_history or [])
        and len(charts) >= 1
    )

    type_evaluable = False
    type_matches: bool | None = None

    if expected_chart_type:
        if charts and charts[0].get("chart_type"):
            type_evaluable = True
            type_matches = charts[0]["chart_type"] == expected_chart_type
            checks["type_matches"] = type_matches
        else:
            notes.append(
                "chart type could not be determined from graph state; "
                "not guessed (not_evaluable)"
            )

    evaluable_checks = [
        name for name, value in checks.items() if value is not None
    ]

    passed = sum(1 for name in evaluable_checks if checks[name] is True)

    accuracy = (
        passed / len(evaluable_checks)
        if evaluable_checks
        else None
    )

    return {
        "accuracy": (
            round(accuracy, 4) if accuracy is not None else None
        ),
        "evaluable": bool(evaluable_checks),
        "checks": checks,
        "type_evaluable": type_evaluable,
        "type_matches": type_matches,
        "notes": notes,
    }


# ---------------------------------------------------------------------------
# Metric 5 + 6 - execution success / task success
# ---------------------------------------------------------------------------


def execution_success(
    *,
    expected_operations: list[str],
    tool_history: list[str],
    final_response_present: bool,
    state_error: str | None,
) -> bool:
    """Execution success only when the whole pipeline succeeded.

    A valid LLM plan alone does not count: every required operation must
    have run successfully, no analytical operation may carry an ":error"
    status, the graph must not have set a state error, and a final response
    must exist.
    """

    if not final_response_present:
        return False

    if state_error:
        return False

    statuses = operation_statuses(tool_history)

    for operation in expected_operations:
        if statuses.get(operation) != "success":
            return False

    for name, status in statuses.items():
        if name in ANALYTICAL_OPERATIONS and status == "error":
            return False

    return True


def task_success(
    *,
    expected_operations: list[str],
    tool_history: list[str],
    final_response_present: bool,
    state_error: str | None,
    parameter_accuracy: float | None,
    expected_visualization: bool,
    visualization: dict[str, Any],
) -> bool:
    """Conservative deterministic task success.

    Requires:
    - execution success (operations present, successful, final response)
    - perfect parameter accuracy (1.0)
    - visualization expectations satisfied (or no visualization expected)

    Semantic answer quality is never judged with an LLM. A visualization
    that cannot be evaluated is treated as unsatisfied (conservative).
    """

    if not execution_success(
        expected_operations=expected_operations,
        tool_history=tool_history,
        final_response_present=final_response_present,
        state_error=state_error,
    ):
        return False

    if parameter_accuracy is None or parameter_accuracy < 1.0:
        return False

    if expected_visualization:
        if visualization.get("evaluable") is not True:
            return False
        if visualization.get("accuracy") != 1.0:
            return False

    return True


# ---------------------------------------------------------------------------
# Error classification
# ---------------------------------------------------------------------------

ERROR_TYPES = (
    "planner_error",
    "tool_execution_error",
    "visualization_error",
    "graph_error",
    "evaluation_error",
)

RATE_LIMIT_MARKERS = (
    "429",
    "rate limit",
    "rate_limit",
    "rate-limit",
)


def is_rate_limit(message: str) -> bool:
    """Detect external provider rate-limit errors (e.g. Groq HTTP 429)."""

    lowered = (message or "").lower()
    return any(marker in lowered for marker in RATE_LIMIT_MARKERS)


def classify_errors(
    *,
    tool_history: list[str],
    plan_present: bool,
    state_error: str | None,
    invoke_error: BaseException | None = None,
) -> list[dict[str, Any]]:
    """Produce structured, machine-readable error records.

    An invocation exception is recorded as graph_error and short-circuits
    further classification (the state may be incomplete). External provider
    rate-limit failures are flagged so they can be clearly distinguished
    from genuine code/test failures.
    """

    errors: list[dict[str, Any]] = []

    if invoke_error is not None:
        record = {
            "type": "graph_error",
            "message": str(invoke_error),
        }
        if is_rate_limit(str(invoke_error)):
            record["rate_limited"] = True
        errors.append(record)
        return errors

    if not plan_present:
        errors.append(
            {
                "type": "planner_error",
                "message": (
                    state_error
                    or "planner produced no analysis plan"
                ),
            }
        )

    statuses = operation_statuses(tool_history)

    for name, status in statuses.items():
        if status != "error":
            continue

        if name == VISUALIZATION_OPERATION:
            errors.append(
                {
                    "type": "visualization_error",
                    "operation": name,
                    "message": (
                        state_error
                        or "chart creation failed"
                    ),
                }
            )
        elif name in ANALYTICAL_OPERATIONS:
            errors.append(
                {
                    "type": "tool_execution_error",
                    "operation": name,
                    "message": (
                        state_error
                        or f"{name} failed"
                    ),
                }
            )

    return errors


# ---------------------------------------------------------------------------
# Metric 7 - independent numeric reference calculations
# ---------------------------------------------------------------------------


def compute_references(
    df: pd.DataFrame,
    expected_operations: list[str],
    expected_parameters: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Recompute reference values from the RAW dataset + expected parameters.

    The calculations are independent of the agent's output. filter_dataset
    has no reference in Phase 2 (the operator contract is broken, so the
    operation cannot execute; there is nothing to compare against).
    """

    references: dict[str, Any] = {}

    for operation in expected_operations:
        params = (expected_parameters or {}).get(operation, {})

        try:
            if operation == "describe_data":
                references[operation] = _describe_reference(df, params)
            elif operation == "aggregate_data":
                references[operation] = _aggregate_reference(df, params)
            elif operation == "rank_dataset":
                references[operation] = _rank_reference(df, params)
            elif operation == "trend_data":
                references[operation] = _trend_reference(df, params)
            elif operation == "filter_dataset":
                references[operation] = {
                    "error": (
                        "filter_dataset reference not computed in Phase 2: "
                        "the planner/filter operator contract mismatch "
                        "prevents execution, so there is no result to verify"
                    )
                }
            else:
                references[operation] = {
                    "error": f"no reference calculation for {operation}"
                }
        except Exception as exc:  # noqa: BLE001 - recorded, not swallowed
            references[operation] = {"error": str(exc)}

    return references


def _describe_reference(
    df: pd.DataFrame,
    params: dict[str, Any],
) -> dict[str, dict[str, Any]]:

    columns = params.get("columns") or []

    reference: dict[str, dict[str, Any]] = {}

    for column in columns:
        if column not in df.columns:
            reference[column] = {"error": f"column '{column}' does not exist"}
            continue

        series = df[column]

        reference[column] = {
            "count": int(series.count()),
            "mean": float(series.mean()),
            "median": float(series.median()),
            "min": float(series.min()),
            "max": float(series.max()),
            "std": (
                float(series.std())
                if len(series) > 1
                else None
            ),
        }

    return reference


def _aggregate_reference(
    df: pd.DataFrame,
    params: dict[str, Any],
) -> dict[str, float | None]:

    group_by = params["group_by"]
    metric = params["metric"]
    aggregation = params.get("aggregation", "sum")

    if group_by not in df.columns:
        return {"error": f"group_by column '{group_by}' does not exist"}

    if metric not in df.columns:
        return {"error": f"metric column '{metric}' does not exist"}

    result = (
        df.groupby(group_by)[metric]
        .agg(aggregation)
        .reset_index()
    )

    return {
        str(row[group_by]): _to_float(row[metric])
        for _, row in result.iterrows()
    }


def _rank_reference(
    df: pd.DataFrame,
    params: dict[str, Any],
) -> list[dict[str, Any]]:

    column = params["column"]
    ascending = bool(params.get("ascending", False))
    limit = params.get("limit")

    if column not in df.columns:
        return [{"error": f"column '{column}' does not exist"}]

    result = df.sort_values(
        by=column,
        ascending=ascending,
    )

    if limit is not None:
        result = result.head(limit)

    return [
        {
            "rank_value": _to_float(row[column]),
            "row_count": len(result),
        }
        for _, row in result.iterrows()
    ]


def _trend_reference(
    df: pd.DataFrame,
    params: dict[str, Any],
) -> dict[str, float | None]:

    date_column = params["date_column"]
    metric = params["metric"]
    aggregation = params.get("aggregation", "sum")
    frequency = params.get("frequency", "month")

    if date_column not in df.columns:
        return {"error": f"date column '{date_column}' does not exist"}

    if metric not in df.columns:
        return {"error": f"metric column '{metric}' does not exist"}

    if frequency not in PERIOD_CODE:
        return {"error": f"unsupported frequency: {frequency}"}

    data = df.copy()

    if not pd.api.types.is_datetime64_any_dtype(data[date_column]):
        data[date_column] = pd.to_datetime(
            data[date_column],
            errors="coerce",
            format="mixed",
        )

    data["_period"] = (
        data[date_column]
        .dt.to_period(PERIOD_CODE[frequency])
        .dt.to_timestamp()
    )

    result = (
        data.groupby("_period")[metric]
        .agg(aggregation)
        .reset_index(name="value")
    )

    return {
        row["_period"].isoformat(): _to_float(row["value"])
        for _, row in result.iterrows()
    }


# ---------------------------------------------------------------------------
# Numeric comparison of agent results vs references
# ---------------------------------------------------------------------------


def compare_numeric(
    *,
    references: dict[str, Any],
    successful_operations: list[str],
    analytics_results: list[dict[str, Any]],
    tolerance: float,
) -> dict[str, Any]:
    """Compare agent analytics results against independent references.

    analytics_results must be the agent's results in the order of the
    successful analytical operations (one result per successful op).
    """

    comparisons: list[dict[str, Any]] = []

    for operation, reference in references.items():

        if isinstance(reference, dict) and reference.get("error"):
            comparisons.append(
                {
                    "operation": operation,
                    "status": "not_evaluable",
                    "reason": reference["error"],
                }
            )
            continue

        if operation not in successful_operations:
            comparisons.append(
                {
                    "operation": operation,
                    "status": "not_evaluable",
                    "reason": (
                        "operation did not execute successfully; "
                        "no agent result to verify"
                    ),
                }
            )
            continue

        index = successful_operations.index(operation)

        if index >= len(analytics_results):
            comparisons.append(
                {
                    "operation": operation,
                    "status": "not_evaluable",
                    "reason": "no analytics result recorded for operation",
                }
            )
            continue

        result = analytics_results[index]

        if operation == "describe_data":
            status = _compare_describe(result, reference, tolerance)
        elif operation == "aggregate_data":
            status = _compare_aggregate(result, reference, tolerance)
        elif operation == "rank_dataset":
            status = _compare_rank(result, reference, tolerance)
        elif operation == "trend_data":
            status = _compare_trend(result, reference, tolerance)
        else:
            status = {
                "status": "not_evaluable",
                "reason": f"no numeric comparison for {operation}",
            }

        comparisons.append(
            {
                "operation": operation,
                **status,
            }
        )

    evaluable = [
        c for c in comparisons if c["status"] != "not_evaluable"
    ]

    if any(c["status"] == "incorrect" for c in comparisons):
        overall = "incorrect"
    elif evaluable:
        overall = "correct"
    else:
        overall = "not_evaluable"

    return {
        "status": overall,
        "comparisons": comparisons,
    }


def _compare_describe(
    result: dict[str, Any],
    reference: dict[str, dict[str, Any]],
    tolerance: float,
) -> dict[str, Any]:

    rows = {row.get("column"): row for row in result.get("data", [])}
    mismatches: list[str] = []
    checked = 0

    for column, expected_stats in reference.items():

        if isinstance(expected_stats, dict) and expected_stats.get("error"):
            mismatches.append(f"{column}: {expected_stats['error']}")
            continue

        row = rows.get(column)

        if row is None:
            mismatches.append(f"column '{column}' missing from agent result")
            continue

        for stat, expected_value in expected_stats.items():
            checked += 1

            actual_value = row.get(stat)

            if not values_close(actual_value, expected_value, tolerance):
                mismatches.append(
                    f"{column}.{stat}: expected {expected_value}, "
                    f"got {actual_value}"
                )

    return {
        "status": "correct" if not mismatches else "incorrect",
        "checked": checked,
        "mismatches": mismatches,
    }


def _compare_aggregate(
    result: dict[str, Any],
    reference: dict[str, float | None],
    tolerance: float,
) -> dict[str, Any]:

    rows = result.get("data", [])

    if len(rows) != len(reference):
        return {
            "status": "incorrect",
            "reason": (
                f"row count mismatch: expected {len(reference)} groups, "
                f"got {len(rows)}"
            ),
            "checked": len(reference),
            "mismatches": ["group count mismatch"],
        }

    agent_values: dict[str, Any] = {}

    for row in rows:
        values = list(row.values())
        if len(values) >= 2:
            agent_values[str(values[0])] = values[-1]

    mismatches: list[str] = []
    checked = 0

    for group, expected_value in reference.items():

        if group not in agent_values:
            mismatches.append(f"group '{group}' missing from agent result")
            continue

        checked += 1

        if not values_close(
            agent_values[group],
            expected_value,
            tolerance,
        ):
            mismatches.append(
                f"{group}: expected {expected_value}, "
                f"got {agent_values[group]}"
            )

    return {
        "status": "correct" if not mismatches else "incorrect",
        "checked": checked,
        "mismatches": mismatches,
    }


def _compare_rank(
    result: dict[str, Any],
    reference: list[dict[str, Any]],
    tolerance: float,
) -> dict[str, Any]:

    rows = result.get("data", [])
    expected_values = [row.get("rank_value") for row in reference]

    if len(rows) != len(reference):
        return {
            "status": "incorrect",
            "reason": (
                f"row count mismatch: expected {len(reference)} rows, "
                f"got {len(rows)}"
            ),
            "checked": len(reference),
            "mismatches": ["row count mismatch"],
        }

    rank_column = None

    for column in ("profit", "revenue", "quantity"):
        if rows and column in rows[0]:
            rank_column = column
            break

    if rank_column is None:
        return {
            "status": "not_evaluable",
            "reason": "rank column not identifiable in agent result",
        }

    mismatches: list[str] = []
    checked = 0

    for index, row in enumerate(rows):
        actual_value = row.get(rank_column)
        expected_value = expected_values[index]
        checked += 1

        if not values_close(actual_value, expected_value, tolerance):
            mismatches.append(
                f"row {index}: expected {expected_value}, got {actual_value}"
            )

    return {
        "status": "correct" if not mismatches else "incorrect",
        "checked": checked,
        "mismatches": mismatches,
    }


def _compare_trend(
    result: dict[str, Any],
    reference: dict[str, float | None],
    tolerance: float,
) -> dict[str, Any]:

    rows = result.get("data", [])
    agent_values = {
        str(row.get("period")): row.get("value")
        for row in rows
        if row.get("period") is not None
    }

    if set(agent_values.keys()) != set(reference.keys()):
        return {
            "status": "incorrect",
            "reason": (
                "period set mismatch: "
                f"expected {len(reference)} periods, got {len(agent_values)}"
            ),
            "checked": len(reference),
            "mismatches": ["period set mismatch"],
        }

    mismatches: list[str] = []
    checked = 0

    for period, expected_value in reference.items():
        checked += 1
        if not values_close(
            agent_values[period],
            expected_value,
            tolerance,
        ):
            mismatches.append(
                f"{period}: expected {expected_value}, "
                f"got {agent_values[period]}"
            )

    return {
        "status": "correct" if not mismatches else "incorrect",
        "checked": checked,
        "mismatches": mismatches,
    }


# ---------------------------------------------------------------------------
# Aggregates over case results
# ---------------------------------------------------------------------------


def aggregate_metrics(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate metrics across case results (0-1 decimals)."""

    total = len(case_results)

    passed = sum(1 for case in case_results if case.get("passed"))

    def mean(values: list[float | None]) -> float | None:
        numbers = [v for v in values if v is not None]
        if not numbers:
            return None
        return round(sum(numbers) / len(numbers), 4)

    operation_accuracy = mean(
        [case.get("operation_accuracy") for case in case_results]
    )

    parameter_accuracy = mean(
        [case.get("parameter_accuracy") for case in case_results]
    )

    visualization_cases = [
        case
        for case in case_results
        if case.get("expected_visualization") is True
        and case.get("visualization_accuracy") is not None
    ]

    visualization_accuracy = mean(
        [case["visualization_accuracy"] for case in visualization_cases]
    )

    execution_success_rate = mean(
        [
            1.0 if case.get("execution_success") else 0.0
            for case in case_results
        ]
    )

    numeric_evaluable = sum(
        1
        for case in case_results
        if case.get("numeric_correctness")
        not in (None, "not_evaluable")
    )

    numeric_correct = sum(
        1
        for case in case_results
        if case.get("numeric_correctness") is True
    )

    error_count = sum(
        len(case.get("errors", [])) for case in case_results
    )

    rate_limited_cases = sum(
        1
        for case in case_results
        if any(
            error.get("rate_limited")
            for error in case.get("errors", [])
        )
    )

    return {
        "total_cases": total,
        "passed_cases": passed,
        "failed_cases": total - passed,
        "task_success_rate": (
            round(passed / total, 4) if total else None
        ),
        "operation_accuracy": operation_accuracy,
        "parameter_accuracy": parameter_accuracy,
        "visualization_accuracy": visualization_accuracy,
        "visualization_accuracy_note": (
            "Mean over cases where a visualization was expected "
            "and could be evaluated."
        ),
        "visualization_evaluable_cases": len(visualization_cases),
        "execution_success_rate": execution_success_rate,
        "numeric_evaluable_cases": numeric_evaluable,
        "numeric_correct_cases": numeric_correct,
        "error_count": error_count,
        "rate_limited_cases": rate_limited_cases,
        "code_failure_cases": (total - passed) - rate_limited_cases,
    }


def category_metrics(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Per-category metrics for the six known categories."""

    grouped: dict[str, list[dict[str, Any]]] = {}

    for case in case_results:
        grouped.setdefault(case.get("category", "unknown"), []).append(case)

    metrics: dict[str, Any] = {}

    for category, cases in sorted(grouped.items()):
        total = len(cases)
        passed = sum(1 for case in cases if case.get("passed"))

        def mean(values: list[float | None]) -> float | None:
            numbers = [v for v in values if v is not None]
            if not numbers:
                return None
            return round(sum(numbers) / len(numbers), 4)

        metrics[category] = {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "task_success_rate": (
                round(passed / total, 4) if total else None
            ),
            "operation_accuracy": mean(
                [case.get("operation_accuracy") for case in cases]
            ),
            "execution_success_rate": mean(
                [
                    1.0 if case.get("execution_success") else 0.0
                    for case in cases
                ]
            ),
        }

    return metrics


def failures_by_category(
    case_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Failed case ids grouped by category."""

    failures: dict[str, Any] = {}

    for case in case_results:
        if case.get("passed"):
            continue

        category = case.get("category", "unknown")

        failures.setdefault(
            category,
            {"failed": 0, "case_ids": []},
        )

        failures[category]["failed"] += 1
        failures[category]["case_ids"].append(case.get("case_id"))

    return failures
