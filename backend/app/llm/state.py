from typing import Any

from pydantic import BaseModel, Field

from ..schemas.common import AnalyticsResult
from ..schemas.visualization import ChartResult
from .planner import AnalysisPlan


class AgentState(BaseModel):
    dataset_id: str

    user_query: str

    messages: list[dict[str, Any]] = Field(
        default_factory=list
    )

    plan: AnalysisPlan | None = None

    analytics_results: list[AnalyticsResult] = Field(
        default_factory=list
    )

    charts: list[ChartResult] = Field(
        default_factory=list
    )

    tool_history: list[str] = Field(
        default_factory=list
    )

    current_operation: int = 0

    iteration: int = 0

    final_response: str | None = None

    error: str | None = None