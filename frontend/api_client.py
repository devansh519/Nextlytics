from dataclasses import dataclass, field
from typing import Any, Optional

import requests

from config import (
    API_BASE_URL,
    QUERY_ENDPOINT,
    QUERY_TIMEOUT_S,
    UPLOAD_ENDPOINT,
    UPLOAD_TIMEOUT_S,
)


class NexlyticsAPIError(Exception):
    pass


@dataclass
class AgentOperation:
    name: str
    status: str = "success"
    detail: Optional[str] = None


@dataclass
class ChartPayload:
    kind: str
    data: Any
    title: Optional[str] = None


@dataclass
class UploadResult:
    dataset_id: str
    filename: str
    rows: Optional[int] = None
    columns: list = field(default_factory=list)


@dataclass
class QueryResult:
    answer: str
    operations: list = field(default_factory=list)
    charts: list = field(default_factory=list)
    raw: Optional[dict] = None


def upload_dataset(file) -> UploadResult:
    try:
        files = {
            "file": (
                file.name,
                file.getvalue(),
                "text/csv",
            )
        }

        response = requests.post(
            f"{API_BASE_URL}{UPLOAD_ENDPOINT}",
            files=files,
            timeout=UPLOAD_TIMEOUT_S,
        )

        response.raise_for_status()

    except requests.exceptions.RequestException as exc:
        raise NexlyticsAPIError(
            f"Couldn't upload the dataset: {exc}"
        ) from exc

    payload = response.json()

    return UploadResult(
        dataset_id=payload.get(
            "dataset_id",
            "",
        ),
        filename=payload.get(
            "filename",
            file.name,
        ),
        rows=payload.get("rows"),
        columns=payload.get(
            "columns",
            [],
        ),
    )


def run_query(
    dataset_id: str,
    query: str,
) -> QueryResult:

    try:
        response = requests.post(
            f"{API_BASE_URL}{QUERY_ENDPOINT}",
            json={
                "dataset_id": dataset_id,
                "query": query,
            },
            timeout=QUERY_TIMEOUT_S,
        )

        response.raise_for_status()

    except requests.exceptions.RequestException as exc:
        raise NexlyticsAPIError(
            f"Analysis failed: {exc}"
        ) from exc

    payload = response.json()

    operations = []

    for operation in payload.get(
        "tool_history",
        [],
    ):
        if isinstance(operation, str):

            if operation.endswith(":error"):
                operations.append(
                    AgentOperation(
                        name=operation.removesuffix(
                            ":error"
                        ),
                        status="error",
                    )
                )
            else:
                operations.append(
                    AgentOperation(
                        name=operation,
                        status="success",
                    )
                )

        elif isinstance(operation, dict):
            operations.append(
                AgentOperation(
                    name=operation.get(
                        "name",
                        "unknown_operation",
                    ),
                    status=operation.get(
                        "status",
                        "success",
                    ),
                    detail=operation.get(
                        "detail"
                    ),
                )
            )

    charts = []

    for chart in payload.get("charts", []):
        if not isinstance(chart, dict):
            continue

        if chart.get("figure") is not None:
            charts.append(
                ChartPayload(
                    kind="plotly",
                    data=chart["figure"],
                    title=chart.get("title"),
                )
            )
            continue

        if chart.get("image_base64") is not None:
            charts.append(
                ChartPayload(
                    kind="image_base64",
                    data=chart["image_base64"],
                    title=chart.get("title"),
                )
            )
            continue

        if chart.get("plotly") is not None:
            charts.append(
                ChartPayload(
                    kind="plotly",
                    data=chart["plotly"],
                    title=chart.get("title"),
                )
            )
            continue

        if chart.get("data") is not None:
            chart_type = chart.get(
                "type",
                "plotly",
            )

            charts.append(
                ChartPayload(
                    kind=chart_type,
                    data=chart["data"],
                    title=chart.get("title"),
                )
            )

    answer = payload.get(
        "final_response"
    )

    if not answer:
        answer = (
            "The agent didn't return an answer."
        )

    return QueryResult(
        answer=answer,
        operations=operations,
        charts=charts,
        raw=payload,
    )