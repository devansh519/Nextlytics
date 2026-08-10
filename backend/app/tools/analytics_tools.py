from typing import Any

import pandas as pd

from ..analytics.aggregation import aggregate
from ..analytics.descriptive import describe
from ..analytics.filtering import filter_data
from ..analytics.ranking import rank_data
from ..analytics.trends import analyze_trend
from ..schemas.common import AnalyticsResult
from ..services.profiling_service import profiling_service


class AnalyticsTools:

    def load_dataset(
        self,
        dataset_id: str,
    ) -> tuple[pd.DataFrame, str]:

        df, file_path = profiling_service.load_dataset(
            dataset_id
        )

        return df, file_path.name

    def _dataframe_to_records(
        self,
        df: pd.DataFrame,
    ) -> list[dict[str, Any]]:

        # Convert timestamps and other Pandas-specific
        # values into JSON-compatible Python values.
        records = df.to_dict(orient="records")

        for record in records:
            for key, value in record.items():

                if isinstance(
                    value,
                    pd.Timestamp,
                ):
                    record[key] = value.isoformat()

                elif pd.isna(value):
                    record[key] = None

        return records

    def aggregate_data(
        self,
        dataset_id: str,
        group_by: str,
        metric: str,
        aggregation: str,
    ) -> AnalyticsResult:

        df, filename = self.load_dataset(
            dataset_id
        )

        result = aggregate(
            df=df,
            group_by=group_by,
            metric=metric,
            aggregation=aggregation,
        )

        return AnalyticsResult(
            operation="aggregation",
            data=self._dataframe_to_records(result),
            columns=result.columns.tolist(),
            metadata={
                "dataset_id": dataset_id,
                "filename": filename,
                "group_by": group_by,
                "metric": metric,
                "aggregation": aggregation,
            },
        )

    def describe_data(
        self,
        dataset_id: str,
        columns: list[str] | None = None,
    ) -> AnalyticsResult:

        df, filename = self.load_dataset(
            dataset_id
        )

        result = describe(
            df=df,
            columns=columns,
        )

        data = [
            {
                "column": column,
                **statistics,
            }
            for column, statistics in result.items()
        ]

        return AnalyticsResult(
            operation="descriptive_statistics",
            data=data,
            columns=[
                "column",
                "count",
                "mean",
                "median",
                "min",
                "max",
                "std",
            ],
            metadata={
                "dataset_id": dataset_id,
                "filename": filename,
            },
        )

    def filter_dataset(
        self,
        dataset_id: str,
        column: str,
        operator: str,
        value: Any,
    ) -> AnalyticsResult:

        df, filename = self.load_dataset(
            dataset_id
        )

        result = filter_data(
            df=df,
            column=column,
            operator=operator,
            value=value,
        )

        return AnalyticsResult(
            operation="filter",
            data=self._dataframe_to_records(result),
            columns=result.columns.tolist(),
            metadata={
                "dataset_id": dataset_id,
                "filename": filename,
                "column": column,
                "operator": operator,
                "value": value,
                "rows_returned": len(result),
            },
        )

    def rank_dataset(
        self,
        dataset_id: str,
        column: str,
        ascending: bool = False,
        limit: int | None = None,
    ) -> AnalyticsResult:

        df, filename = self.load_dataset(
            dataset_id
        )

        result = rank_data(
            df=df,
            column=column,
            ascending=ascending,
            limit=limit,
        )

        return AnalyticsResult(
            operation="ranking",
            data=self._dataframe_to_records(result),
            columns=result.columns.tolist(),
            metadata={
                "dataset_id": dataset_id,
                "filename": filename,
                "column": column,
                "ascending": ascending,
                "limit": limit,
            },
        )

    def trend_data(
        self,
        dataset_id: str,
        date_column: str,
        metric: str,
        aggregation: str = "sum",
        frequency: str = "month",
    ) -> AnalyticsResult:

        df, filename = self.load_dataset(
            dataset_id
        )

        # The raw CSV may contain strings even though the
        # profiler detected the column as datetime.
        if not pd.api.types.is_datetime64_any_dtype(
            df[date_column]
        ):
            df[date_column] = pd.to_datetime(
                df[date_column],
                errors="coerce",
                format="mixed",
            )

        result = analyze_trend(
            df=df,
            date_column=date_column,
            metric=metric,
            aggregation=aggregation,
            frequency=frequency,
        )

        return AnalyticsResult(
            operation="trend",
            data=self._dataframe_to_records(result),
            columns=result.columns.tolist(),
            metadata={
                "dataset_id": dataset_id,
                "filename": filename,
                "date_column": date_column,
                "metric": metric,
                "aggregation": aggregation,
                "frequency": frequency,
            },
        )


analytics_tools = AnalyticsTools()