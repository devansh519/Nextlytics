import pandas as pd
import pytest

from backend.app.analytics.aggregation import aggregate


def test_sum_profit_by_region():

    df = pd.DataFrame(
        {
            "region": [
                "North",
                "North",
                "South",
                "South",
            ],
            "profit": [
                100,
                200,
                300,
                400,
            ],
        }
    )

    result = aggregate(
        df=df,
        group_by="region",
        metric="profit",
        aggregation="sum",
    )

    north_profit = result.loc[
        result["region"] == "North",
        "profit",
    ].iloc[0]

    south_profit = result.loc[
        result["region"] == "South",
        "profit",
    ].iloc[0]

    assert north_profit == 300
    assert south_profit == 700


def test_invalid_group_by_column():

    df = pd.DataFrame(
        {
            "region": ["North", "South"],
            "profit": [100, 200],
        }
    )

    with pytest.raises(ValueError, match="Group-by column"):
        aggregate(
            df=df,
            group_by="country",
            metric="profit",
            aggregation="sum",
        )


def test_invalid_metric_column():

    df = pd.DataFrame(
        {
            "region": ["North", "South"],
            "profit": [100, 200],
        }
    )

    with pytest.raises(ValueError, match="Metric column"):
        aggregate(
            df=df,
            group_by="region",
            metric="revenue",
            aggregation="sum",
        )


def test_non_numeric_metric():

    df = pd.DataFrame(
        {
            "region": ["North", "South"],
            "category": ["A", "B"],
        }
    )

    with pytest.raises(ValueError, match="must be numeric"):
        aggregate(
            df=df,
            group_by="region",
            metric="category",
            aggregation="sum",
        )

@pytest.mark.parametrize(
    "aggregation,expected",
    [
        ("sum", 300),
        ("mean", 150),
        ("median", 150),
        ("min", 100),
        ("max", 200),
    ],
)
def test_aggregation_types(
    aggregation,
    expected,
):

    df = pd.DataFrame(
        {
            "region": ["North", "North"],
            "profit": [100, 200],
        }
    )

    result = aggregate(
        df=df,
        group_by="region",
        metric="profit",
        aggregation=aggregation,
    )

    assert result.iloc[0]["profit"] == expected