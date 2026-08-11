from backend.app.schemas.common import AnalyticsResult
from backend.app.schemas.visualization import ChartResult
from backend.app.tools.visualization_tools import (
    visualization_tools,
)


ANALYTICS_RESULT = AnalyticsResult(
    operation="aggregation",
    data=[
        {
            "region": "North",
            "profit": 62000,
        },
        {
            "region": "South",
            "profit": 51000,
        },
        {
            "region": "East",
            "profit": 44000,
        },
    ],
    columns=[
        "region",
        "profit",
    ],
    metadata={
        "dataset_id": "test-dataset",
    },
)


def test_create_bar_chart():

    result = visualization_tools.create_chart(
        analytics_result=ANALYTICS_RESULT,
        chart_type="bar",
        x="region",
        y="profit",
        title="Profit by Region",
    )

    assert isinstance(result, ChartResult)
    assert result.chart_type == "bar"
    assert result.figure
    assert "data" in result.figure
    assert "layout" in result.figure


def test_create_line_chart():

    result = visualization_tools.create_chart(
        analytics_result=ANALYTICS_RESULT,
        chart_type="line",
        x="region",
        y="profit",
    )

    assert isinstance(result, ChartResult)
    assert result.chart_type == "line"
    assert len(result.figure["data"]) > 0


def test_create_scatter_chart():

    result = visualization_tools.create_chart(
        analytics_result=ANALYTICS_RESULT,
        chart_type="scatter",
        x="region",
        y="profit",
    )

    assert isinstance(result, ChartResult)
    assert result.chart_type == "scatter"


def test_create_pie_chart():

    result = visualization_tools.create_chart(
        analytics_result=ANALYTICS_RESULT,
        chart_type="pie",
        x="region",
        y="profit",
    )

    assert isinstance(result, ChartResult)
    assert result.chart_type == "pie"


def test_empty_analytics_result():

    empty_result = AnalyticsResult(
        operation="aggregation",
        data=[],
        columns=[],
    )

    try:

        visualization_tools.create_chart(
            analytics_result=empty_result,
            chart_type="bar",
            x="region",
            y="profit",
        )

    except ValueError as exc:

        assert "empty data" in str(exc).lower()

    else:

        assert False