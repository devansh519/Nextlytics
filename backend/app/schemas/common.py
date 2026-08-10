from typing import Any

from pydantic import BaseModel, Field


class AnalyticsResult(BaseModel):
    operation: str

    data: list[dict[str, Any]] = Field(
        default_factory=list
    )

    columns: list[str] = Field(
        default_factory=list
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )

    warnings: list[str] = Field(
        default_factory=list
    )