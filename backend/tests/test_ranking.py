import pandas as pd
import pytest

from backend.app.analytics.ranking import rank_data


@pytest.fixture
def sales_data():

    return pd.DataFrame(
        {
            "region": [
                "North",
                "South",
                "East",
                "West",
            ],
            "profit": [
                5000,
                12000,
                3000,
                18000,
            ],
        }
    )


def test_rank_descending(sales_data):

    result = rank_data(
        df=sales_data,
        column="profit",
    )

    assert result["profit"].tolist() == [
        18000,
        12000,
        5000,
        3000,
    ]


def test_rank_ascending(sales_data):

    result = rank_data(
        df=sales_data,
        column="profit",
        ascending=True,
    )

    assert result["profit"].tolist() == [
        3000,
        5000,
        12000,
        18000,
    ]


def test_top_n(sales_data):

    result = rank_data(
        df=sales_data,
        column="profit",
        limit=2,
    )

    assert len(result) == 2
    assert result["profit"].tolist() == [
        18000,
        12000,
    ]


def test_bottom_n(sales_data):

    result = rank_data(
        df=sales_data,
        column="profit",
        ascending=True,
        limit=2,
    )

    assert len(result) == 2
    assert result["profit"].tolist() == [
        3000,
        5000,
    ]


def test_invalid_column(sales_data):

    with pytest.raises(
        ValueError,
        match="Column 'revenue' does not exist",
    ):
        rank_data(
            df=sales_data,
            column="revenue",
        )


def test_invalid_limit(sales_data):

    with pytest.raises(
        ValueError,
        match="Limit must be greater than zero",
    ):
        rank_data(
            df=sales_data,
            column="profit",
            limit=0,
        )