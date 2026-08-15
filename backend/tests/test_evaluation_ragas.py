import asyncio

import pytest

from backend.evaluation.ragas import (
    RagasCaseResult,
    build_evaluation_context,
    evaluate_case,
    summarize_results,
)


def test_build_evaluation_context_from_analytics_results():

    contexts = build_evaluation_context(
        analytics_results=[
            {
                "operation": "descriptive_statistics",
                "data": [
                    {
                        "column": "profit",
                        "mean": 2236.0386,
                    }
                ],
            }
        ]
    )

    assert len(contexts) == 1
    assert "descriptive_statistics" in contexts[0]
    assert "2236.0386" in contexts[0]


def test_build_evaluation_context_includes_charts():

    contexts = build_evaluation_context(
        analytics_results=[
            {
                "operation": "aggregate_data",
                "data": [
                    {"region": "East", "profit": 1000}
                ],
            }
        ],
        charts=[
            {
                "chart_type": "bar",
                "x": "region",
                "y": "profit",
            }
        ],
    )

    assert len(contexts) == 2
    assert "analytics result" in contexts[0]
    assert "visualization metadata" in contexts[1]
    assert "bar" in contexts[1]


def test_build_evaluation_context_empty():

    assert build_evaluation_context([]) == []


def test_ragas_case_result_serialization():

    result = RagasCaseResult(
        case_id="describe_001",
        answer_relevancy=0.9,
        factual_correctness=0.8,
        faithfulness=0.95,
        average_score=0.8833333333,
        skipped_metrics=[],
        errors=[],
    )

    data = result.to_dict()

    assert data["case_id"] == "describe_001"
    assert data["answer_relevancy"] == 0.9
    assert data["factual_correctness"] == 0.8
    assert data["faithfulness"] == 0.95


def test_summarize_results():

    results = [
        RagasCaseResult(
            case_id="case_1",
            answer_relevancy=0.8,
            factual_correctness=0.9,
            faithfulness=1.0,
            average_score=0.9,
            skipped_metrics=[],
            errors=[],
        ),
        RagasCaseResult(
            case_id="case_2",
            answer_relevancy=0.6,
            factual_correctness=0.7,
            faithfulness=0.8,
            average_score=0.7,
            skipped_metrics=[],
            errors=[],
        ),
    ]

    summary = summarize_results(results)

    assert summary["total_cases"] == 2

    assert summary["answer_relevancy"]["evaluated_cases"] == 2
    assert summary["answer_relevancy"]["mean"] == pytest.approx(0.7)

    assert summary["factual_correctness"]["mean"] == pytest.approx(0.8)
    assert summary["faithfulness"]["mean"] == pytest.approx(0.9)
    assert summary["average_score"]["mean"] == pytest.approx(0.8)

    assert summary["cases_with_errors"] == 0
    assert summary["cases_with_skipped_metrics"] == 0


def test_summarize_results_does_not_fabricate_missing_scores():

    results = [
        RagasCaseResult(
            case_id="case_1",
            answer_relevancy=0.8,
            factual_correctness=None,
            faithfulness=0.9,
            average_score=0.85,
            skipped_metrics=["factual_correctness"],
            errors=[],
        )
    ]

    summary = summarize_results(results)

    assert summary["total_cases"] == 1

    assert summary["factual_correctness"]["evaluated_cases"] == 0
    assert summary["factual_correctness"]["mean"] is None

    assert summary["cases_with_skipped_metrics"] == 1


def test_evaluate_case_missing_response_does_not_call_llm():

    case = {
        "case_id": "empty_001",
        "question": "What is the average profit?",
        "result": {
            "final_response": "",
            "analytics_results": [],
        },
    }

    class FailingLLM:

        def __getattr__(self, name):
            raise AssertionError(
                f"LLM should not be called: {name}"
            )

    result = asyncio.run(
        evaluate_case(
            case,
            evaluator_llm=FailingLLM(),
        )
    )

    assert result.case_id == "empty_001"
    assert result.answer_relevancy is None
    assert result.factual_correctness is None
    assert result.faithfulness is None
    assert result.average_score is None
    assert result.errors


def test_evaluate_case_without_reference_skips_factual_correctness(
    monkeypatch,
):

    class FakeMetricResult:

        def __init__(self, value):
            self.value = value

    class FakeAnswerRelevancy:

        def __init__(self, llm=None):
            pass

        async def ascore(self, **kwargs):
            return FakeMetricResult(0.8)

    class FakeFaithfulness:

        def __init__(self, llm=None):
            pass

        async def ascore(self, **kwargs):
            return FakeMetricResult(0.9)

    monkeypatch.setattr(
        "backend.evaluation.ragas.AnswerRelevancy",
        FakeAnswerRelevancy,
    )

    monkeypatch.setattr(
        "backend.evaluation.ragas.Faithfulness",
        FakeFaithfulness,
    )

    case = {
        "case_id": "describe_001",
        "question": "What is the average profit?",
        "result": {
            "final_response": "The average profit is $2,236.04.",
            "analytics_results": [
                {
                    "operation": "descriptive_statistics",
                    "data": [
                        {
                            "column": "profit",
                            "mean": 2236.0386,
                        }
                    ],
                }
            ],
        },
    }

    result = asyncio.run(
        evaluate_case(
            case,
            evaluator_llm=object(),
        )
    )

    assert result.case_id == "describe_001"
    assert result.answer_relevancy == pytest.approx(0.8)
    assert result.faithfulness == pytest.approx(0.9)
    assert result.factual_correctness is None
    assert "factual_correctness" in result.skipped_metrics
    assert result.average_score == pytest.approx(0.85)
    assert result.errors == []


def test_evaluate_case_with_reference_runs_factual_correctness(
    monkeypatch,
):

    class FakeMetricResult:

        def __init__(self, value):
            self.value = value

    class FakeAnswerRelevancy:

        def __init__(self, llm=None):
            pass

        async def ascore(self, **kwargs):
            return FakeMetricResult(0.9)

    class FakeFactualCorrectness:

        def __init__(self, llm=None):
            pass

        async def ascore(self, **kwargs):
            assert kwargs["reference"] == (
                "The average profit is $2,236.04."
            )
            return FakeMetricResult(0.95)

    class FakeFaithfulness:

        def __init__(self, llm=None):
            pass

        async def ascore(self, **kwargs):
            return FakeMetricResult(0.9)

    monkeypatch.setattr(
        "backend.evaluation.ragas.AnswerRelevancy",
        FakeAnswerRelevancy,
    )

    monkeypatch.setattr(
        "backend.evaluation.ragas.FactualCorrectness",
        FakeFactualCorrectness,
    )

    monkeypatch.setattr(
        "backend.evaluation.ragas.Faithfulness",
        FakeFaithfulness,
    )

    case = {
        "case_id": "describe_001",
        "question": "What is the average profit?",
        "reference_answer": (
            "The average profit is $2,236.04."
        ),
        "result": {
            "final_response": (
                "The average profit is $2,236.04."
            ),
            "analytics_results": [
                {
                    "operation": "descriptive_statistics",
                    "data": [
                        {
                            "column": "profit",
                            "mean": 2236.0386,
                        }
                    ],
                }
            ],
        },
    }

    result = asyncio.run(
        evaluate_case(
            case,
            evaluator_llm=object(),
        )
    )

    assert result.answer_relevancy == pytest.approx(0.9)
    assert result.factual_correctness == pytest.approx(0.95)
    assert result.faithfulness == pytest.approx(0.9)

    assert result.average_score == pytest.approx(
        (0.9 + 0.95 + 0.9) / 3
    )

    assert result.skipped_metrics == []
    assert result.errors == []