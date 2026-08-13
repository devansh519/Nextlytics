from types import SimpleNamespace

import pytest

from backend.app.llm.planner import planner


def mock_response(content):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=content
                )
            )
        ]
    )


def test_average_profit_plan(monkeypatch):

    response = mock_response(
        """
        {
            "operations": [
                {
                    "name": "describe_data",
                    "columns": ["profit"]
                }
            ],
            "visualization": false,
            "chart_type": null
        }
        """
    )

    monkeypatch.setattr(
        "backend.app.llm.planner.llm_provider.chat",
        lambda **kwargs: response,
    )

    plan = planner.plan(
        "What is the average profit?"
    )

    assert any(
        operation.name == "describe_data"
        for operation in plan.operations
    )

    assert plan.visualization is False
    assert plan.chart_type is None


def test_monthly_revenue_plan(monkeypatch):

    response = mock_response(
        """
        {
            "operations": [
                {
                    "name": "trend_data",
                    "date_column": "order_date",
                    "metric": "revenue",
                    "aggregation": "sum",
                    "frequency": "month"
                }
            ],
            "visualization": true,
            "chart_type": "line"
        }
        """
    )

    monkeypatch.setattr(
        "backend.app.llm.planner.llm_provider.chat",
        lambda **kwargs: response,
    )

    plan = planner.plan(
        "Show me monthly revenue."
    )

    assert any(
        operation.name == "trend_data"
        for operation in plan.operations
    )

    assert plan.visualization is True
    assert plan.chart_type == "line"


def test_profit_by_region_plan(monkeypatch):

    response = mock_response(
        """
        {
            "operations": [
                {
                    "name": "aggregate_data",
                    "group_by": "region",
                    "metric": "profit",
                    "aggregation": "sum"
                }
            ],
            "visualization": true,
            "chart_type": "bar"
        }
        """
    )

    monkeypatch.setattr(
        "backend.app.llm.planner.llm_provider.chat",
        lambda **kwargs: response,
    )

    plan = planner.plan(
        "Create a chart showing profit by region."
    )

    assert any(
        operation.name == "aggregate_data"
        for operation in plan.operations
    )

    assert plan.visualization is True
    assert plan.chart_type == "bar"


def test_planner_retries_after_invalid_response(
    monkeypatch,
):

    responses = [
        mock_response(
            '{"operations": [invalid json'
        ),
        mock_response(
            """
            {
                "operations": [
                    {
                        "name": "describe_data",
                        "columns": ["profit"]
                    }
                ],
                "visualization": false,
                "chart_type": null
            }
            """
        ),
    ]

    calls = []

    def mock_chat(**kwargs):
        calls.append(kwargs)
        return responses.pop(0)

    monkeypatch.setattr(
        "backend.app.llm.planner.llm_provider.chat",
        mock_chat,
    )

    plan = planner.plan(
        "What is the average profit?"
    )

    assert len(calls) == 2

    assert any(
        operation.name == "describe_data"
        for operation in plan.operations
    )


def test_planner_fails_after_retry(
    monkeypatch,
):

    responses = [
        mock_response(
            '{"operations": [invalid json'
        ),
        mock_response(
            '{"operations": [still invalid'
        ),
    ]

    calls = []

    def mock_chat(**kwargs):
        calls.append(kwargs)
        return responses.pop(0)

    monkeypatch.setattr(
        "backend.app.llm.planner.llm_provider.chat",
        mock_chat,
    )

    with pytest.raises(ValueError):
        planner.plan(
            "What is the average profit?"
        )

    assert len(calls) == 2