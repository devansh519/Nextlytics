import pandas as pd
import pytest

from backend.app.analytics.trends import analyze_trend


@pytest.fixture
def sales_data():

    return pd.DataFrame(
        {
            "order_date": pd.to_datetime(
                [
                    "2026-01-05",
                    "2026-01-15",
                    "2026-02-10",
                    "2026-02-20",
                    "2026-03-05",
                ]
            ),
            "revenue": [
                1000,
                2000,
                3000,
                4000,
                5000,
            ],
            "profit": [
                200,
                400,
                600,
                800,
                1000,
            ],
        }
    )


def test_monthly_revenue_sum(sales_data):

    result = analyze_trend(
        df=sales_data,
        date_column="order_date",
        metric="revenue",
        aggregation="sum",
        frequency="month",
    )

    assert len(result) == 3

    assert result["value"].tolist() == [
        3000,
        7000,
        5000,
    ]


def test_monthly_profit_mean(sales_data):

    result = analyze_trend(
        df=sales_data,
        date_column="order_date",
        metric="profit",
        aggregation="mean",
        frequency="month",
    )

    assert result["value"].tolist() == [
        300,
        700,
        1000,
    ]


def test_daily_revenue(sales_data):

    result = analyze_trend(
        df=sales_data,
        date_column="order_date",
        metric="revenue",
        frequency="day",
    )

    assert len(result) == 5


def test_count_by_month(sales_data):

    result = analyze_trend(
        df=sales_data,
        date_column="order_date",
        metric="revenue",
        aggregation="count",
        frequency="month",
    )

    assert result["value"].tolist() == [
        2,
        2,
        1,
    ]


def test_invalid_date_column(sales_data):

    with pytest.raises(
        ValueError,
        match="Date column 'created_at' does not exist",
    ):
        analyze_trend(
            df=sales_data,
            date_column="created_at",
            metric="revenue",
        )


def test_invalid_metric(sales_data):

    with pytest.raises(
        ValueError,
        match="Metric column 'sales' does not exist",
    ):
        analyze_trend(
            df=sales_data,
            date_column="order_date",
            metric="sales",
        )


def test_non_datetime_column():

    df = pd.DataFrame(
        {
            "order_date": [
                "2026-01-01",
                "2026-01-02",
            ],
            "revenue": [
                100,
                200,
            ],
        }
    )

    with pytest.raises(
        ValueError,
        match="must be datetime",
    ):
        analyze_trend(
            df=df,
            date_column="order_date",
            metric="revenue",
        )


def test_invalid_frequency(sales_data):

    with pytest.raises(
        ValueError,
        match="Unsupported frequency",
    ):
        analyze_trend(
            df=sales_data,
            date_column="order_date",
            metric="revenue",
            frequency="decade",
        )