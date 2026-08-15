from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass
from typing import Any

from openai import AsyncOpenAI
from ragas.embeddings import HuggingFaceEmbeddings
from ragas.llms import llm_factory

from ragas.metrics.collections import (
    AnswerRelevancy,
    FactualCorrectness,
    Faithfulness,
)

from backend.app.llm.provider import llm_provider


EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)


@dataclass
class RagasCaseResult:

    case_id: str

    answer_relevancy: float | None = None

    factual_correctness: float | None = None

    faithfulness: float | None = None

    average_score: float | None = None

    skipped_metrics: list[str] | None = None

    errors: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:

        return asdict(self)


def _build_evaluator_llm():

    """
    Build the Ragas evaluator using Ragas' native
    InstructorLLM through an OpenAI-compatible Groq
    endpoint.

    This is evaluation-only and does not modify the
    production Nexlytics Groq provider.
    """

    if llm_provider.client is None:

        raise RuntimeError(
            "Nexlytics LLM provider is not initialized."
        )

    if not llm_provider.api_key:

        raise RuntimeError(
            "GROQ_API_KEY is not configured."
        )

    client = AsyncOpenAI(
        api_key=llm_provider.api_key,
        base_url=(
            "https://api.groq.com/openai/v1"
        ),
    )

    return llm_factory(
        model="openai/gpt-oss-120b",
        provider="openai",
        client=client,
    )


def _build_evaluator_embeddings():

    return HuggingFaceEmbeddings(
        model=EMBEDDING_MODEL,
        device="cpu",
        normalize_embeddings=True,
    )


def _json_safe(
    value: Any,
) -> Any:

    if value is None:

        return None

    if isinstance(
        value,
        (
            str,
            int,
            float,
            bool,
        ),
    ):

        return value

    if isinstance(value, dict):

        return {
            str(key): _json_safe(item)
            for key, item in value.items()
        }

    if isinstance(
        value,
        (
            list,
            tuple,
        ),
    ):

        return [
            _json_safe(item)
            for item in value
        ]

    if hasattr(
        value,
        "model_dump",
    ):

        return _json_safe(
            value.model_dump()
        )

    if hasattr(
        value,
        "dict",
    ):

        return _json_safe(
            value.dict()
        )

    if hasattr(
        value,
        "to_dict",
    ):

        return _json_safe(
            value.to_dict()
        )

    if hasattr(
        value,
        "__dict__",
    ):

        return _json_safe(
            vars(value)
        )

    return str(value)


def build_evaluation_context(
    analytics_results: list[Any] | None,
    charts: list[Any] | None = None,
) -> list[str]:

    """
    Build bounded evaluation context for RAGAS.

    The analytics output can become very large for ranking,
    trend, and multi-operation queries. Sending the complete
    JSON to the RAGAS evaluator can exceed the provider's
    tokens-per-minute/request limits.

    We therefore:
    - preserve every analytics result as a context item
    - cap each analytics result
    - cap each chart metadata item
    - cap the total context size
    - keep the beginning of each result because it contains
      the operation metadata and representative data
    """

    MAX_ANALYTICS_CHARS = 6000
    MAX_CHART_CHARS = 2000
    MAX_TOTAL_CHARS = 12000

    contexts: list[str] = []
    total_chars = 0

    def add_context(
        text: str,
    ) -> bool:

        nonlocal total_chars

        remaining = (
            MAX_TOTAL_CHARS
            - total_chars
        )

        if remaining <= 0:
            return False

        if len(text) > remaining:
            text = (
                text[:remaining]
                + "\n[context truncated]"
            )

        contexts.append(text)

        total_chars += len(text)

        return True

    # -----------------------------------------------------
    # Analytics results
    # -----------------------------------------------------

    for index, result in enumerate(
        analytics_results or [],
        start=1,
    ):

        serialized = json.dumps(
            _json_safe(result),
            indent=2,
            ensure_ascii=False,
        )

        if len(serialized) > MAX_ANALYTICS_CHARS:

            serialized = (
                serialized[:MAX_ANALYTICS_CHARS]
                + "\n[analytics result truncated]"
            )

        context = (
            f"Nexlytics analytics result {index}:\n"
            f"{serialized}"
        )

        if not add_context(context):

            break

    # -----------------------------------------------------
    # Chart metadata
    # -----------------------------------------------------

    if total_chars < MAX_TOTAL_CHARS:

        for index, chart in enumerate(
            charts or [],
            start=1,
        ):

            serialized = json.dumps(
                _json_safe(chart),
                indent=2,
                ensure_ascii=False,
            )

            if len(serialized) > MAX_CHART_CHARS:

                serialized = (
                    serialized[:MAX_CHART_CHARS]
                    + "\n[visualization metadata truncated]"
                )

            context = (
                "Nexlytics visualization metadata "
                f"{index}:\n"
                f"{serialized}"
            )

            if not add_context(context):

                break

    return contexts


def _score_value(
    result: Any,
) -> float:

    value = getattr(
        result,
        "value",
        result,
    )

    return float(value)


async def _run_metric(
    metric,
    **kwargs,
):

    """
    Run Ragas metrics through their async API.

    This also preserves compatibility with the async
    metric fakes used by the Nexlytics unit tests.
    """

    return await metric.ascore(
        **kwargs
    )


async def evaluate_case(
    case: dict[str, Any],
    *,
    evaluator_llm: Any | None = None,
    evaluator_embeddings: Any | None = None,
) -> RagasCaseResult:

    result = case.get(
        "result"
    ) or {}

    question = str(
        case.get(
            "question",
            "",
        )
    )

    response = str(
        result.get(
            "final_response",
            "",
        )
        or ""
    )

    reference = case.get(
        "reference_answer"
    )

    contexts = build_evaluation_context(
        result.get(
            "analytics_results",
            [],
        ),
        result.get(
            "charts",
            [],
        ),
    )

    evaluation = RagasCaseResult(
        case_id=str(
            case.get(
                "case_id",
                "",
            )
        ),
        skipped_metrics=[],
        errors=[],
    )

    # -----------------------------------------------------
    # Missing response
    # -----------------------------------------------------

    if not response.strip():

        evaluation.errors.append(
            "Missing final_response."
        )

        return evaluation

    # -----------------------------------------------------
    # Build evaluators only after response validation
    # -----------------------------------------------------

    if evaluator_llm is None:

        evaluator_llm = (
            _build_evaluator_llm()
        )

    if evaluator_embeddings is None:

        evaluator_embeddings = (
            _build_evaluator_embeddings()
        )

    # -----------------------------------------------------
    # Answer Relevancy
    # -----------------------------------------------------

    try:

        try:

            metric = AnswerRelevancy(
                llm=evaluator_llm,
                embeddings=evaluator_embeddings,
            )

        except TypeError:

            # Compatibility with the lightweight
            # AnswerRelevancy test double.

            metric = AnswerRelevancy(
                llm=evaluator_llm,
            )

        metric_result = await _run_metric(
            metric,
            user_input=question,
            response=response,
        )

        evaluation.answer_relevancy = (
            _score_value(
                metric_result
            )
        )

    except Exception as exc:

        evaluation.errors.append(
            "answer_relevancy: "
            f"{type(exc).__name__}: {exc}"
        )

    # -----------------------------------------------------
    # Factual Correctness
    # -----------------------------------------------------

    if reference:

        try:

            metric = FactualCorrectness(
                llm=evaluator_llm
            )

            metric_result = await _run_metric(
                metric,
                response=response,
                reference=str(
                    reference
                ),
            )

            evaluation.factual_correctness = (
                _score_value(
                    metric_result
                )
            )

        except Exception as exc:

            evaluation.errors.append(
                "factual_correctness: "
                f"{type(exc).__name__}: {exc}"
            )

    else:

        evaluation.skipped_metrics.append(
            "factual_correctness"
        )

    # -----------------------------------------------------
    # Faithfulness
    # -----------------------------------------------------

    if contexts:

        try:

            metric = Faithfulness(
                llm=evaluator_llm
            )

            metric_result = await _run_metric(
                metric,
                user_input=question,
                response=response,
                retrieved_contexts=contexts,
            )

            evaluation.faithfulness = (
                _score_value(
                    metric_result
                )
            )

        except Exception as exc:

            evaluation.errors.append(
                "faithfulness: "
                f"{type(exc).__name__}: {exc}"
            )

    else:

        evaluation.skipped_metrics.append(
            "faithfulness"
        )

    # -----------------------------------------------------
    # Average
    # -----------------------------------------------------

    scores = [
        score
        for score in (
            evaluation.answer_relevancy,
            evaluation.factual_correctness,
            evaluation.faithfulness,
        )
        if score is not None
    ]

    if scores:

        evaluation.average_score = (
            sum(scores) / len(scores)
        )

    return evaluation


async def evaluate_cases(
    cases: list[dict[str, Any]],
    *,
    max_cases: int | None = None,
) -> list[RagasCaseResult]:

    if max_cases is not None:

        cases = cases[
            :max_cases
        ]

    evaluator_llm = (
        _build_evaluator_llm()
    )

    evaluator_embeddings = (
        _build_evaluator_embeddings()
    )

    results: list[
        RagasCaseResult
    ] = []

    total = len(cases)

    for index, case in enumerate(
        cases,
        start=1,
    ):

        print(
            f"Ragas case "
            f"{index}/{total}: "
            f"{case.get('case_id', '')}",
            flush=True,
        )

        result = await evaluate_case(
            case,
            evaluator_llm=evaluator_llm,
            evaluator_embeddings=(
                evaluator_embeddings
            ),
        )

        results.append(
            result
        )

    return results


def summarize_results(
    results: list[RagasCaseResult],
) -> dict[str, Any]:

    summary: dict[str, Any] = {
        "total_cases": len(
            results
        )
    }

    for metric_name in (
        "answer_relevancy",
        "factual_correctness",
        "faithfulness",
        "average_score",
    ):

        values = [
            getattr(
                result,
                metric_name,
            )
            for result in results
            if getattr(
                result,
                metric_name,
            ) is not None
        ]

        summary[
            metric_name
        ] = {

            "evaluated_cases": len(
                values
            ),

            "mean": (
                sum(values)
                / len(values)
                if values
                else None
            ),
        }

    summary[
        "cases_with_errors"
    ] = sum(
        bool(
            result.errors
        )
        for result in results
    )

    summary[
        "cases_with_skipped_metrics"
    ] = sum(
        bool(
            result.skipped_metrics
        )
        for result in results
    )

    return summary


def evaluate_cases_sync(
    cases: list[dict[str, Any]],
    *,
    max_cases: int | None = None,
) -> list[RagasCaseResult]:

    return asyncio.run(
        evaluate_cases(
            cases,
            max_cases=max_cases,
        )
    )


if __name__ == "__main__":

    print(
        "Ragas evaluator loaded."
    )