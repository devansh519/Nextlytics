from typing import Any

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException

from ...llm.graph.graph import analyst_graph
from ...schemas.analysis import (
    AnalysisQuery,
    AnalysisResponse,
)


router = APIRouter(
    prefix="/analysis",
    tags=["analysis"],
)


def make_json_safe(value: Any) -> Any:
    if value is None:
        return None

    if isinstance(value, np.ndarray):
        return value.tolist()

    if isinstance(value, np.generic):
        return value.item()

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if isinstance(value, pd.DataFrame):
        return value.to_dict(orient="records")

    if isinstance(value, pd.Series):
        return value.tolist()

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if hasattr(value, "model_dump"):
        return make_json_safe(
            value.model_dump()
        )

    if hasattr(value, "__dict__"):
        return make_json_safe(
            vars(value)
        )

    if isinstance(
        value,
        (str, int, float, bool),
    ):
        return value

    return str(value)


@router.post(
    "/query",
    response_model=AnalysisResponse,
)
def analyze_dataset(
    request: AnalysisQuery,
) -> AnalysisResponse:

    result = analyst_graph.invoke(
        {
            "dataset_id": request.dataset_id,
            "user_query": request.query,
        }
    )

    if result.get("error"):
        raise HTTPException(
            status_code=400,
            detail=result["error"],
        )

    safe_result = make_json_safe(result)

    return AnalysisResponse(
        final_response=safe_result.get(
            "final_response"
        ),
        tool_history=safe_result.get(
            "tool_history",
            [],
        ),
        analytics_results=safe_result.get(
            "analytics_results",
            [],
        ),
        charts=safe_result.get(
            "charts",
            [],
        ),
        error=safe_result.get(
            "error"
        ),
    )