from typing import Literal

import pandas as pd


TrendFrequency = Literal[
    "day",
    "week",
    "month",
    "quarter",
    "year",
]

TrendAggregation = Literal[
    "sum",
    "mean",
    "median",
    "min",
    "max",
    "count",
]


FREQUENCY_MAP = {
    "day": "D",
    "week": "W",
    "month": "ME",
    "quarter": "QE",
    "year": "YE",
}


def analyze_trend(
    df: pd.DataFrame,
    date_column: str,
    metric: str,
    aggregation: TrendAggregation = "sum",
    frequency: TrendFrequency = "month",
) -> pd.DataFrame:

    # Validate date column
    if date_column not in df.columns:
        raise ValueError(
            f"Date column '{date_column}' does not exist."
        )

    # Validate metric
    if metric not in df.columns:
        raise ValueError(
            f"Metric column '{metric}' does not exist."
        )

    # Validate date dtype
    if not pd.api.types.is_datetime64_any_dtype(
        df[date_column]
    ):
        raise ValueError(
            f"Column '{date_column}' must be datetime."
        )

    # Validate metric dtype
    if (
        aggregation != "count"
        and not pd.api.types.is_numeric_dtype(df[metric])
    ):
        raise ValueError(
            f"Metric '{metric}' must be numeric."
        )

    # Validate frequency
    if frequency not in FREQUENCY_MAP:
        raise ValueError(
            f"Unsupported frequency: {frequency}"
        )

    result = df.copy()

    result["_period"] = (
        result[date_column]
        .dt.to_period(
            {
                "day": "D",
                "week": "W",
                "month": "M",
                "quarter": "Q",
                "year": "Y",
            }[frequency]
        )
        .dt.to_timestamp()
    )

    if aggregation == "count":
        result = (
            result.groupby("_period")
            .size()
            .reset_index(name="value")
        )
    else:
        result = (
            result.groupby("_period")[metric]
            .agg(aggregation)
            .reset_index(name="value")
        )

    result = result.rename(
        columns={"_period": "period"}
    )

    return result.sort_values("period").reset_index(
        drop=True
    )