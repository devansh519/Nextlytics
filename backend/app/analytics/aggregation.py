from typing import Literal

import pandas as pd


AggregationType = Literal[
    "sum",
    "mean",
    "median",
    "min",
    "max",
    "count",
]


def aggregate(
    df: pd.DataFrame,
    group_by: str,
    metric: str,
    aggregation: AggregationType,
) -> pd.DataFrame:

    if group_by not in df.columns:
        raise ValueError(
            f"Group-by column '{group_by}' does not exist."
        )

    if metric not in df.columns:
        raise ValueError(
            f"Metric column '{metric}' does not exist."
        )

    if not pd.api.types.is_numeric_dtype(
        df[metric]
    ):
        raise ValueError(
            f"Metric '{metric}' must be numeric."
        )

    result = (
        df.groupby(group_by)[metric]
        .agg(aggregation)
        .reset_index()
    )

    return result