"""
Live V1 evaluation runner for Nexlytics.

Runs the golden evaluation cases against the REAL Nexlytics graph and
stores the raw execution results for downstream deterministic, runtime,
and Ragas evaluation.

Important:
- This is intentionally a LIVE runner and therefore calls the configured
  LLM provider.
- Normal pytest must not call this module.
- No evaluation score is fabricated here.
- Raw agent output is preserved so later evaluators can recompute scores.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.llm.graph.graph import analyst_graph


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CASES_PATH = (
    PROJECT_ROOT / "backend" / "evaluation" / "cases.json"
)
DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT / "backend" / "evaluation" / "reports" / "live_results.json"
)


def _json_safe(value: Any) -> Any:
    """Convert Nexlytics/Pydantic objects into JSON-safe values."""

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, dict):
        return {
            str(key): _json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]

    if hasattr(value, "model_dump"):
        return _json_safe(value.model_dump())

    if hasattr(value, "dict"):
        return _json_safe(value.dict())

    if hasattr(value, "to_dict"):
        return _json_safe(value.to_dict())

    if hasattr(value, "__dict__"):
        return _json_safe(vars(value))

    return str(value)


def load_cases(path: Path) -> list[dict[str, Any]]:
    """Load and validate the golden evaluation cases."""

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        cases = data
    elif isinstance(data, dict):
        cases = data.get("cases", [])
    else:
        raise ValueError(
            f"Unsupported cases.json structure: {type(data).__name__}"
        )

    if not isinstance(cases, list):
        raise ValueError("Evaluation cases must be a list.")

    if not cases:
        raise ValueError("No evaluation cases found.")

    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise ValueError(
                f"Case {index} must be a JSON object."
            )

        if not case.get("case_id"):
            raise ValueError(
                f"Case {index} is missing case_id."
            )

        question = (
            case.get("question")
            or case.get("user_query")
            or case.get("input")
        )

        if not question:
            raise ValueError(
                f"Case {case.get('case_id')} is missing its question."
            )

    return cases


def _extract_dataset_id(case: dict[str, Any]) -> str:
    """
    Get the dataset ID from the case.

    The current golden cases store dataset_id at the case level.
    Supporting dataset.id as a fallback keeps this runner tolerant of
    small schema changes without inventing an ID.
    """

    dataset_id = case.get("dataset_id")

    if dataset_id:
        return str(dataset_id)

    dataset = case.get("dataset")

    if isinstance(dataset, dict) and dataset.get("id"):
        return str(dataset["id"])

    raise ValueError(
        f"Case {case.get('case_id')} has no dataset_id."
    )


def _extract_question(case: dict[str, Any]) -> str:
    question = (
        case.get("question")
        or case.get("user_query")
        or case.get("input")
    )

    if not question:
        raise ValueError(
            f"Case {case.get('case_id')} has no question."
        )

    return str(question)


def run_case(case: dict[str, Any]) -> dict[str, Any]:
    """Run one golden case against the real graph."""

    case_id = str(case["case_id"])
    dataset_id = _extract_dataset_id(case)
    question = _extract_question(case)

    started = time.perf_counter()

    try:
        result = analyst_graph.invoke(
            {
                "dataset_id": dataset_id,
                "user_query": question,
            }
        )

        elapsed_ms = (
            time.perf_counter() - started
        ) * 1000

        trace = result.get("runtime_trace")

        trace_data = (
            _json_safe(trace)
            if trace is not None
            else None
        )

        return {
            "case_id": case_id,
            "dataset_id": dataset_id,
            "question": question,
            "reference_answer": case.get(
                "reference_answer"
            ),
            "expected_operations": _json_safe(
                case.get("expected_operations", [])
            ),
            "expected_parameters": _json_safe(
                case.get("expected_parameters", {})
            ),
            "expected_visualization": case.get(
                "expected_visualization"
            ),
            "expected_chart_type": case.get(
                "expected_chart_type"
            ),
            "status": "success",
            "wall_clock_latency_ms": round(
                elapsed_ms,
                2,
            ),
            "result": _json_safe(result),
            "runtime_trace": trace_data,
            "error": None,
        }

    except Exception as exc:

        elapsed_ms = (
            time.perf_counter() - started
        ) * 1000

        return {
            "case_id": case_id,
            "dataset_id": dataset_id,
            "question": question,
            "reference_answer": case.get(
                "reference_answer"
            ),
            "expected_operations": _json_safe(
                case.get("expected_operations", [])
            ),
            "expected_parameters": _json_safe(
                case.get("expected_parameters", {})
            ),
            "expected_visualization": case.get(
                "expected_visualization"
            ),
            "expected_chart_type": case.get(
                "expected_chart_type"
            ),
            "status": "error",
            "wall_clock_latency_ms": round(
                elapsed_ms,
                2,
            ),
            "result": None,
            "runtime_trace": None,
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }


def run_cases(
    cases: list[dict[str, Any]],
    *,
    start_index: int = 0,
    limit: int | None = None,
) -> dict[str, Any]:
    """
    Run selected golden cases sequentially.

    Sequential execution is intentional because live evaluation consumes
    provider tokens and may hit rate limits.
    """

    selected = cases[start_index:]

    if limit is not None:
        selected = selected[:limit]

    started_at = datetime.now(timezone.utc).isoformat()

    results: list[dict[str, Any]] = []

    for position, case in enumerate(
        selected,
        start=start_index + 1,
    ):
        print(
            f"[{position}/{len(cases)}] "
            f"{case['case_id']} ...",
            flush=True,
        )

        result = run_case(case)
        results.append(result)

        print(
            f"    {result['status']} "
            f"({result['wall_clock_latency_ms']:.0f} ms)",
            flush=True,
        )

        if result["status"] == "error":
            error = result["error"]
            print(
                f"    {error['type']}: {error['message']}",
                flush=True,
            )

    finished_at = datetime.now(timezone.utc).isoformat()

    successful = sum(
        result["status"] == "success"
        for result in results
    )

    failed = len(results) - successful

    return {
        "evaluation": "nexlytics_live_v1",
        "started_at": started_at,
        "finished_at": finished_at,
        "total_cases_requested": len(cases),
        "cases_executed": len(results),
        "cases_succeeded": successful,
        "cases_failed": failed,
        "results": results,
    }


def save_results(
    report: dict[str, Any],
    output_path: Path,
) -> None:
    """Persist raw live evaluation output."""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Run Nexlytics golden cases against the "
            "live LangGraph agent."
        )
    )

    parser.add_argument(
        "--cases",
        type=Path,
        default=DEFAULT_CASES_PATH,
        help="Path to the golden cases JSON file.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path for raw live evaluation results.",
    )

    parser.add_argument(
        "--start",
        type=int,
        default=0,
        help="Zero-based case index to start from.",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of cases to execute.",
    )

    args = parser.parse_args()

    if args.start < 0:
        parser.error("--start cannot be negative.")

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be greater than zero.")

    cases = load_cases(args.cases)

    if args.start >= len(cases):
        parser.error(
            f"--start must be less than {len(cases)}."
        )

    report = run_cases(
        cases,
        start_index=args.start,
        limit=args.limit,
    )

    save_results(
        report,
        args.output,
    )

    print()
    print("=" * 60)
    print("LIVE EVALUATION COMPLETE")
    print("=" * 60)
    print(
        f"Executed: {report['cases_executed']}"
    )
    print(
        f"Succeeded: {report['cases_succeeded']}"
    )
    print(
        f"Failed: {report['cases_failed']}"
    )
    print(
        f"Output: {args.output}"
    )

    return 0 if report["cases_failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())