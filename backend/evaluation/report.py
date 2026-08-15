"""
Nexlytics V1 evaluation report builder.

Combines raw live-run results with:
- deterministic evaluation results
- runtime/business metrics
- optional Ragas results

This module does not call the LLM and does not invent scores.
Missing metrics remain None.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_LIVE_RESULTS = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "reports"
    / "live_results.json"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "reports"
    / "v1_report.json"
)


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(data: Any, path: Path) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _mean(values: list[Any]) -> float | None:
    numeric = [
        number
        for value in values
        if (number := _safe_float(value)) is not None
    ]

    if not numeric:
        return None

    return mean(numeric)


def _extract_metrics(trace: Any) -> dict[str, Any]:
    if not trace:
        return {}

    if isinstance(trace, dict):
        metrics = trace.get("metrics")

        if isinstance(metrics, dict):
            return metrics

        return {}

    return {}


def build_runtime_summary(
    live_results: list[dict[str, Any]],
) -> dict[str, Any]:

    successful = [
        result
        for result in live_results
        if result.get("status") == "success"
    ]

    traces = [
        _extract_metrics(result.get("runtime_trace"))
        for result in successful
    ]

    traces = [
        trace
        for trace in traces
        if trace
    ]

    return {
        "evaluated_cases": len(successful),
        "avg_latency_ms": _mean(
            [
                result.get("wall_clock_latency_ms")
                for result in successful
            ]
        ),
        "avg_trace_latency_ms": _mean(
            [
                trace.get("latency_ms")
                for trace in traces
            ]
        ),
        "avg_llm_calls": _mean(
            [
                trace.get("llm_calls")
                for trace in traces
            ]
        ),
        "avg_tool_calls": _mean(
            [
                trace.get("tool_calls")
                for trace in traces
            ]
        ),
        "avg_iterations": _mean(
            [
                trace.get("iterations")
                for trace in traces
            ]
        ),
        "avg_retries": _mean(
            [
                trace.get("retries")
                for trace in traces
            ]
        ),
        "avg_input_tokens": _mean(
            [
                trace.get("input_tokens")
                for trace in traces
            ]
        ),
        "avg_output_tokens": _mean(
            [
                trace.get("output_tokens")
                for trace in traces
            ]
        ),
        "avg_total_tokens": _mean(
            [
                trace.get("total_tokens")
                for trace in traces
            ]
        ),
        "runtime_errors": sum(
            int(trace.get("errors", 0) or 0)
            for trace in traces
        ),
    }


def build_live_summary(
    live_results: list[dict[str, Any]],
) -> dict[str, Any]:

    total = len(live_results)

    successful = sum(
        result.get("status") == "success"
        for result in live_results
    )

    failed = total - successful

    return {
        "total_cases": total,
        "successful_cases": successful,
        "failed_cases": failed,
        "success_rate": (
            successful / total
            if total
            else None
        ),
        "failure_rate": (
            failed / total
            if total
            else None
        ),
    }


def build_deterministic_summary(
    deterministic_results: list[dict[str, Any]] | None,
) -> dict[str, Any] | None:

    if not deterministic_results:
        return None

    total = len(deterministic_results)

    passed = sum(
        bool(
            result.get("passed")
            if "passed" in result
            else result.get("success")
        )
        for result in deterministic_results
    )

    return {
        "total_cases": total,
        "passed_cases": passed,
        "failed_cases": total - passed,
        "pass_rate": (
            passed / total
            if total
            else None
        ),
    }


def build_ragas_summary(
    ragas_results: list[dict[str, Any]] | None,
) -> dict[str, Any] | None:

    if not ragas_results:
        return None

    metric_names = (
        "answer_relevancy",
        "factual_correctness",
        "faithfulness",
        "average_score",
    )

    summary = {
        "total_cases": len(ragas_results),
    }

    for metric_name in metric_names:

        values = [
            result.get(metric_name)
            for result in ragas_results
            if result.get(metric_name) is not None
        ]

        summary[metric_name] = {
            "evaluated_cases": len(values),
            "mean": _mean(values),
        }

    summary["cases_with_errors"] = sum(
        bool(result.get("errors"))
        for result in ragas_results
    )

    return summary


def build_report(
    live_report: dict[str, Any],
    *,
    deterministic_results: list[dict[str, Any]] | None = None,
    ragas_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:

    live_results = live_report.get(
        "results",
        [],
    )

    return {
        "evaluation": "nexlytics_v1",
        "source": {
            "live_evaluation": live_report,
        },
        "summary": {
            "live": build_live_summary(
                live_results
            ),
            "deterministic": build_deterministic_summary(
                deterministic_results
            ),
            "runtime": build_runtime_summary(
                live_results
            ),
            "ragas": build_ragas_summary(
                ragas_results
            ),
        },
        "cases": {
            "live": live_results,
            "deterministic": deterministic_results,
            "ragas": ragas_results,
        },
    }


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Build the Nexlytics V1 evaluation report "
            "from existing evaluation artifacts."
        )
    )

    parser.add_argument(
        "--live-results",
        type=Path,
        default=DEFAULT_LIVE_RESULTS,
        help="Raw live evaluation JSON.",
    )

    parser.add_argument(
        "--deterministic-results",
        type=Path,
        default=None,
        help="Optional deterministic evaluation JSON.",
    )

    parser.add_argument(
        "--ragas-results",
        type=Path,
        default=None,
        help="Optional Ragas evaluation JSON.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output V1 report JSON.",
    )

    args = parser.parse_args()

    live_report = load_json(
        args.live_results
    )

    deterministic_results = None

    if args.deterministic_results:
        data = load_json(
            args.deterministic_results
        )

        if isinstance(data, dict):
            deterministic_results = data.get(
                "results",
                []
            )
        else:
            deterministic_results = data

    ragas_results = None

    if args.ragas_results:
        data = load_json(
            args.ragas_results
        )

        if isinstance(data, dict):
            ragas_results = data.get(
                "results",
                []
            )
        else:
            ragas_results = data

    report = build_report(
        live_report,
        deterministic_results=deterministic_results,
        ragas_results=ragas_results,
    )

    save_json(
        report,
        args.output,
    )

    print("=" * 60)
    print("NEXLYTICS V1 REPORT")
    print("=" * 60)

    summary = report["summary"]

    live = summary["live"]

    print(
        f"Cases: {live['total_cases']}"
    )

    print(
        f"Success rate: "
        f"{live['success_rate']}"
    )

    runtime = summary["runtime"]

    print(
        f"Avg latency: "
        f"{runtime['avg_latency_ms']} ms"
    )

    print(
        f"Avg tool calls: "
        f"{runtime['avg_tool_calls']}"
    )

    print(
        f"Avg total tokens: "
        f"{runtime['avg_total_tokens']}"
    )

    if summary["deterministic"] is not None:
        print(
            "Deterministic pass rate: "
            f"{summary['deterministic']['pass_rate']}"
        )

    if summary["ragas"] is not None:
        print(
            "Ragas answer relevancy: "
            f"{summary['ragas']['answer_relevancy']['mean']}"
        )

        print(
            "Ragas faithfulness: "
            f"{summary['ragas']['faithfulness']['mean']}"
        )

        print(
            "Ragas factual correctness: "
            f"{summary['ragas']['factual_correctness']['mean']}"
        )

    print(
        f"Report: {args.output}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())