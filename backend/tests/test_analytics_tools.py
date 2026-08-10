import pandas as pd

from backend.app.tools.analytics_tools import (
    AnalyticsTools,
)


def test_dataframe_to_records():

    tools = AnalyticsTools()

    df = pd.DataFrame(
        {
            "region": ["North", "South"],
            "profit": [100, 200],
        }
    )

    result = tools._dataframe_to_records(df)

    assert result == [
        {
            "region": "North",
            "profit": 100,
        },
        {
            "region": "South",
            "profit": 200,
        },
    ]

def test_aggregate_tool(monkeypatch):

    tools = AnalyticsTools()

    df = pd.DataFrame(
        {
            "region": [
                "North",
                "North",
                "South",
            ],
            "profit": [
                100,
                200,
                300,
            ],
        }
    )

    def fake_load_dataset(dataset_id):
        return df, "test.csv"

    monkeypatch.setattr(
        tools,
        "load_dataset",
        fake_load_dataset,
    )

    result = tools.aggregate_data(
        dataset_id="test-id",
        group_by="region",
        metric="profit",
        aggregation="sum",
    )

    assert result.operation == "aggregation"

    assert result.columns == [
        "region",
        "profit",
    ]

    assert result.metadata["dataset_id"] == "test-id"

    assert result.data == [
        {
            "region": "North",
            "profit": 300,
        },
        {
            "region": "South",
            "profit": 300,
        },
    ]

def test_describe_tool(monkeypatch):

    tools = AnalyticsTools()

    df = pd.DataFrame(
        {
            "revenue": [
                100,
                200,
                300,
            ],
        }
    )

    def fake_load_dataset(dataset_id):
        return df, "test.csv"

    monkeypatch.setattr(
        tools,
        "load_dataset",
        fake_load_dataset,
    )

    result = tools.describe_data(
        dataset_id="test-id",
        columns=["revenue"],
    )

    assert result.operation == (
        "descriptive_statistics"
    )

    assert result.data[0]["column"] == "revenue"
    assert result.data[0]["mean"] == 200