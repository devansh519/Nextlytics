from typing import Any

from pydantic import BaseModel, Field

from ..schemas.common import AnalyticsResult
from ..schemas.visualization import ChartResult


class AgentState(BaseModel):

    dataset_id: str

    user_query: str

    messages: list[dict[str, Any]] = Field(
        default_factory=list
    )

    analytics_results: list[AnalyticsResult] = Field(
        default_factory=list
    )

    charts: list[ChartResult] = Field(
        default_factory=list
    )

    tool_history: list[str] = Field(
        default_factory=list
    )

    iteration: int = 0

    final_response: str | None = None

    error: str | None = None