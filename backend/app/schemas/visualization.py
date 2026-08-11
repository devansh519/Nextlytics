from typing import Any

from pydantic import BaseModel, Field


class ChartResult(BaseModel):
    chart_type: str
    figure: dict[str, Any] = Field(
        default_factory=dict
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict
    )