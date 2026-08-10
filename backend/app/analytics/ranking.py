import pandas as pd


def rank_data(
    df: pd.DataFrame,
    column: str,
    ascending: bool = False,
    limit: int | None = None,
) -> pd.DataFrame:

    if column not in df.columns:
        raise ValueError(
            f"Column '{column}' does not exist."
        )

    if limit is not None and limit <= 0:
        raise ValueError(
            "Limit must be greater than zero."
        )

    result = df.sort_values(
        by=column,
        ascending=ascending,
    ).copy()

    if limit is not None:
        result = result.head(limit)

    return result