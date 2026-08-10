import pandas as pd
import pytest

from backend.app.analytics.descriptive import describe


def test_describe_numeric_column():

    df = pd.DataFrame(
        {
            "profit": [100, 200, 300, 400],
        }
    )

    result = describe(
        df,
        columns=["profit"],
    )

    assert result["profit"]["count"] == 4
    assert result["profit"]["mean"] == 250
    assert result["profit"]["median"] == 250
    assert result["profit"]["min"] == 100
    assert result["profit"]["max"] == 400

def test_describe_all_numeric_columns():

    df = pd.DataFrame(
        {
            "region": ["North", "South"],
            "revenue": [1000, 2000],
            "profit": [300, 500],
        }
    )

    result = describe(df)

    assert "revenue" in result
    assert "profit" in result
    assert "region" not in result

def test_describe_non_numeric_column():

    df = pd.DataFrame(
        {
            "category": ["A", "B"],
        }
    )

    with pytest.raises(
        ValueError,
        match="must be numeric",
    ):
        describe(
            df,
            columns=["category"],
        )