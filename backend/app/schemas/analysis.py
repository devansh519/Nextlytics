from typing import Any

from pydantic import BaseModel, Field


class AnalysisQuery(BaseModel):
    dataset_id: str
    query: str


class AnalysisResponse(BaseModel):
    final_response: str | None = None

    tool_history: list[str] = Field(
        default_factory=list
    )

    analytics_results: list[Any] = Field(
        default_factory=list
    )

    charts: list[Any] = Field(
        default_factory=list
    )

    error: str | None = None