"""
Live Ragas evaluation runner for Nexlytics.

Reads raw results produced by live_runner.py and evaluates the actual
Nexlytics responses with the Ragas evaluator.

This runner:
- does NOT execute the Nexlytics agent again
- does NOT fabricate missing reference answers
- skips FactualCorrectness when reference_answer is absent
- preserves per-case errors instead of aborting the entire run
- writes a JSON artifact suitable for report.py

Usage:
    uv run python -m backend.evaluation.ragas_runner --limit 3

Then, after validation:
    uv run python -m backend.evaluation.ragas_runner
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from backend.evaluation.ragas import (
    evaluate_cases_sync,
    summarize_results,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INPUT = (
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
    / "ragas_results.json"
)


def load_json(path: Path) -> Any:
    """Load a JSON artifact."""

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def save_json(
    data: Any,
    path: Path,
) -> None:
    """Save a JSON artifact."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )


def build_ragas_cases(
    live_report: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Convert live_runner output into the input shape expected by
    backend.evaluation.ragas.evaluate_cases().
    """

    live_results = live_report.get(
        "results",
        [],
    )

    if not isinstance(live_results, list):
        raise ValueError(
            "live_results.json must contain a 'results' list."
        )

    cases: list[dict[str, Any]] = []

    for item in live_results:

        if not isinstance(item, dict):
            continue

        # Failed live cases have no usable agent result.
        # Keep them out of Ragas; their failure is already captured
        # by live_runner.
        if item.get("status") != "success":
            continue

        result = item.get("result")

        if not isinstance(result, dict):
            continue

        cases.append(
            {
                "case_id": item.get(
                    "case_id",
                    "",
                ),
                "question": item.get(
                    "question",
                    "",
                ),
                "reference_answer": item.get(
                    "reference_answer"
                ),
                "result": {
                    "final_response": result.get(
                        "final_response",
                        "",
                    ),
                    "analytics_results": result.get(
                        "analytics_results",
                        [],
                    ),
                    "charts": result.get(
                        "charts",
                        [],
                    ),
                },
            }
        )

    return cases


def run_ragas(
    live_report: dict[str, Any],
    *,
    limit: int | None = None,
) -> dict[str, Any]:

    cases = build_ragas_cases(
        live_report
    )

    if not cases:
        raise ValueError(
            "No successful live cases are available "
            "for Ragas evaluation."
        )

    if limit is not None:
        cases = cases[:limit]

    print(
        f"Running Ragas on {len(cases)} case(s)...",
        flush=True,
    )

    results = evaluate_cases_sync(
        cases,
    )

    serialized_results = [
        result.to_dict()
        for result in results
    ]

    summary = summarize_results(
        results,
    )

    return {
        "evaluation": "nexlytics_ragas_v1",
        "source": {
            "live_evaluation": "live_results.json",
            "cases_available": len(
                live_report.get(
                    "results",
                    [],
                )
            ),
            "cases_evaluated": len(results),
        },
        "summary": summary,
        "results": serialized_results,
    }


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Run Ragas on existing Nexlytics "
            "live evaluation results."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Raw live evaluation JSON.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Ragas output JSON.",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help=(
            "Evaluate only the first N successful "
            "live cases. Useful for smoke tests."
        ),
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit <= 0:
        parser.error(
            "--limit must be greater than zero."
        )

    live_report = load_json(
        args.input
    )

    report = run_ragas(
        live_report,
        limit=args.limit,
    )

    save_json(
        report,
        args.output,
    )

    print()
    print("=" * 60)
    print("RAGAS EVALUATION COMPLETE")
    print("=" * 60)

    summary = report["summary"]

    print(
        f"Cases: {summary['total_cases']}"
    )

    print(
        "Answer relevancy: "
        f"{summary['answer_relevancy']['mean']}"
    )

    print(
        "Factual correctness: "
        f"{summary['factual_correctness']['mean']}"
    )

    print(
        "Faithfulness: "
        f"{summary['faithfulness']['mean']}"
    )

    print(
        "Average score: "
        f"{summary['average_score']['mean']}"
    )

    print(
        f"Cases with errors: "
        f"{summary['cases_with_errors']}"
    )

    print(
        f"Output: {args.output}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())