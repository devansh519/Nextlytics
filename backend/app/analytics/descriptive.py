import pandas as pd


def describe(
    df: pd.DataFrame,
    columns: list[str] | None = None,
) -> dict:

    if columns is None:
        columns = df.select_dtypes(
            include="number"
        ).columns.tolist()

    if not columns:
        raise ValueError(
            "No numeric columns available for analysis."
        )

    statistics = {}

    for column in columns:

        if column not in df.columns:
            raise ValueError(
                f"Column '{column}' does not exist."
            )

        if not pd.api.types.is_numeric_dtype(
            df[column]
        ):
            raise ValueError(
                f"Column '{column}' must be numeric."
            )

        series = df[column]

        statistics[column] = {
            "count": int(series.count()),
            "mean": float(series.mean()),
            "median": float(series.median()),
            "min": float(series.min()),
            "max": float(series.max()),
            "std": float(series.std())
            if len(series) > 1
            else None,
        }

    return statistics