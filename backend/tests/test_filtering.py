import pandas as pd
import pytest

from backend.app.analytics.filtering import filter_data


@pytest.fixture
def sales_data():

    return pd.DataFrame(
        {
            "region": [
                "North",
                "South",
                "North",
                "West",
            ],
            "revenue": [
                5000,
                12000,
                18000,
                7000,
            ],
            "category": [
                "Electronics",
                "Furniture",
                "Electronics",
                "Office Supplies",
            ],
        }
    )


def test_filter_greater_than(sales_data):

    result = filter_data(
        df=sales_data,
        column="revenue",
        operator="gt",
        value=10000,
    )

    assert len(result) == 2
    assert result["revenue"].tolist() == [
        12000,
        18000,
    ]


def test_filter_equal(sales_data):

    result = filter_data(
        df=sales_data,
        column="region",
        operator="eq",
        value="North",
    )

    assert len(result) == 2
    assert all(result["region"] == "North")


def test_filter_not_equal(sales_data):

    result = filter_data(
        df=sales_data,
        column="region",
        operator="neq",
        value="North",
    )

    assert len(result) == 2
    assert all(result["region"] != "North")


def test_filter_contains(sales_data):

    result = filter_data(
        df=sales_data,
        column="category",
        operator="contains",
        value="office",
    )

    assert len(result) == 1
    assert result.iloc[0]["category"] == "Office Supplies"


def test_invalid_column(sales_data):

    with pytest.raises(
        ValueError,
        match="Column 'profit' does not exist",
    ):
        filter_data(
            df=sales_data,
            column="profit",
            operator="gt",
            value=100,
        )


def test_contains_requires_string_column():

    df = pd.DataFrame(
        {
            "revenue": [100, 200, 300],
        }
    )

    with pytest.raises(
        ValueError,
        match="requires a string column",
    ):
        filter_data(
            df=df,
            column="revenue",
            operator="contains",
            value="10",
        )