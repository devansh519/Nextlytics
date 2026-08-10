from typing import Any, Literal

import pandas as pd


FilterOperator = Literal[
    "eq",
    "neq",
    "gt",
    "gte",
    "lt",
    "lte",
    "contains",
]


def filter_data(
    df: pd.DataFrame,
    column: str,
    operator: FilterOperator,
    value: Any,
) -> pd.DataFrame:

    if column not in df.columns:
        raise ValueError(
            f"Column '{column}' does not exist."
        )

    series = df[column]

    if operator == "eq":
        mask = series == value

    elif operator == "neq":
        mask = series != value

    elif operator == "gt":
        mask = series > value

    elif operator == "gte":
        mask = series >= value

    elif operator == "lt":
        mask = series < value

    elif operator == "lte":
        mask = series <= value

    elif operator == "contains":

        if not pd.api.types.is_string_dtype(series):
            raise ValueError(
                f"Operator 'contains' requires a string column."
            )

        mask = series.str.contains(
            str(value),
            case=False,
            na=False,
        )

    else:
        raise ValueError(
            f"Unsupported filter operator: {operator}"
        )

    return df.loc[mask].copy()