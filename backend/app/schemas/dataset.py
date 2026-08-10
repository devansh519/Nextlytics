from typing import Any

from pydantic import BaseModel


class ColumnProfile(BaseModel):
    name: str
    dtype: str
    non_null_count: int
    null_count: int
    null_percentage: float
    unique_count: int


class NumericStatistics(BaseModel):
    min: float | None = None
    max: float | None = None
    mean: float | None = None
    median: float | None = None
    std: float | None = None


class DatasetProfileResponse(BaseModel):
    dataset_id: str
    filename: str

    rows: int
    columns: int

    numeric_columns: list[str]
    categorical_columns: list[str]
    datetime_columns: list[str]

    missing_values: dict[str, int]
    column_profiles: list[ColumnProfile]

    numeric_statistics: dict[str, NumericStatistics]