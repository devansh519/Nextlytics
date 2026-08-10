from pathlib import Path

import pandas as pd

from ..storage.local_storage import storage


class ProfilingService:

    def load_dataset(
        self,
        dataset_id: str,
    ) -> tuple[pd.DataFrame, Path]:

        file_path = storage.get_dataset_path(dataset_id)

        if file_path is None:
            raise FileNotFoundError(
                f"Dataset '{dataset_id}' was not found."
            )

        if file_path.suffix.lower() == ".csv":
            df = pd.read_csv(file_path)

        elif file_path.suffix.lower() == ".xlsx":
            df = pd.read_excel(file_path)

        else:
            raise ValueError(
                "Unsupported dataset format."
            )

        return df, file_path

    def detect_datetime_columns(
        self,
        df: pd.DataFrame,
    ) -> list[str]:

        datetime_columns = []

        for column in df.columns:

            # Already a datetime
            if pd.api.types.is_datetime64_any_dtype(df[column]):
                datetime_columns.append(column)
                continue

            # Check string/object columns
            if pd.api.types.is_string_dtype(df[column]):

                converted = pd.to_datetime(
                    df[column],
                    errors="coerce",
                    format="mixed",
                )

                valid_ratio = converted.notna().mean()

                if valid_ratio >= 0.8:
                    datetime_columns.append(column)

        return datetime_columns

    def profile_dataset(
        self,
        dataset_id: str,
    ) -> dict:

        df, file_path = self.load_dataset(dataset_id)

        # -----------------------------------------
        # Detect and convert datetime columns
        # -----------------------------------------

        datetime_columns = self.detect_datetime_columns(df)

        for column in datetime_columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="coerce",
                format="mixed",
            )

        # -----------------------------------------
        # Detect column types
        # -----------------------------------------

        numeric_columns = df.select_dtypes(
            include="number"
        ).columns.tolist()

        categorical_columns = df.select_dtypes(
            include=[
                "object",
                "category",
                "string",
                "bool",
            ]
        ).columns.tolist()

        # -----------------------------------------
        # Column profiles
        # -----------------------------------------

        column_profiles = []

        for column in df.columns:

            null_count = int(
                df[column].isna().sum()
            )

            non_null_count = int(
                df[column].notna().sum()
            )

            column_profiles.append(
                {
                    "name": column,
                    "dtype": str(
                        df[column].dtype
                    ),
                    "non_null_count": non_null_count,
                    "null_count": null_count,
                    "null_percentage": round(
                        (null_count / len(df)) * 100,
                        2,
                    )
                    if len(df) > 0
                    else 0.0,
                    "unique_count": int(
                        df[column].nunique(
                            dropna=True
                        )
                    ),
                }
            )

        # -----------------------------------------
        # Missing values
        # -----------------------------------------

        missing_values = {
            column: int(
                df[column].isna().sum()
            )
            for column in df.columns
            if df[column].isna().sum() > 0
        }

        # -----------------------------------------
        # Numeric statistics
        # -----------------------------------------

        numeric_statistics = {}

        for column in numeric_columns:

            series = df[column]

            numeric_statistics[column] = {
                "min": float(series.min()),
                "max": float(series.max()),
                "mean": float(series.mean()),
                "median": float(series.median()),
                "std": float(series.std())
                if len(series) > 1
                else None,
            }

        # -----------------------------------------
        # Final response
        # -----------------------------------------

        return {
            "dataset_id": dataset_id,
            "filename": file_path.name,

            "rows": len(df),
            "columns": len(df.columns),

            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns,
            "datetime_columns": datetime_columns,

            "missing_values": missing_values,
            "column_profiles": column_profiles,
            "numeric_statistics": numeric_statistics,
        }


profiling_service = ProfilingService()