import json
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from .provider import llm_provider


OperationName = Literal[
    "aggregate_data",
    "describe_data",
    "filter_dataset",
    "rank_dataset",
    "trend_data",
]


class Operation(BaseModel):
    name: OperationName
    column: str | None = None
    columns: list[str] | None = None
    metric: str | None = None
    group_by: str | None = None
    operator: str | None = None
    value: Any | None = None
    ascending: bool = False
    limit: int | None = None
    date_column: str | None = None
    aggregation: str | None = None
    frequency: str | None = None


class AnalysisPlan(BaseModel):
    operations: list[Operation]
    visualization: bool = False
    chart_type: Literal[
        "bar",
        "line",
        "scatter",
        "pie",
        None,
    ] = None


PLANNER_SYSTEM_PROMPT = """
You are the planning component of Nexlytics, an AI data analysis system.

Your job is ONLY to create a structured execution plan.

You do NOT execute tools.
You do NOT calculate values.
You do NOT answer the user.

Return ONLY valid JSON.

AVAILABLE OPERATIONS

describe_data
Use for averages, mean, median, min, max, standard deviation,
and descriptive statistics.

Example:
"What is the average profit?"

{
  "name": "describe_data",
  "columns": ["profit"]
}

aggregate_data
Use when grouping a metric by a categorical column.

Example:
"Show profit by region."

{
  "name": "aggregate_data",
  "group_by": "region",
  "metric": "profit",
  "aggregation": "sum"
}

filter_dataset
Use when the user wants rows matching a condition.

Example:
"Show orders where profit is greater than 5000."

{
  "name": "filter_dataset",
  "column": "profit",
  "operator": ">",
  "value": 5000
}

rank_dataset
Use for highest, lowest, top, bottom, or ranking requests.

Example:
"Show the top 5 orders by profit."

{
  "name": "rank_dataset",
  "column": "profit",
  "ascending": false,
  "limit": 5
}

trend_data
Use for time-based analysis.

Example:
"Show monthly revenue."

{
  "name": "trend_data",
  "date_column": "order_date",
  "metric": "revenue",
  "aggregation": "sum",
  "frequency": "month"
}

VISUALIZATION

Set visualization=true when:

1. The user explicitly asks for a chart, graph, visualization,
   plotting, or visualizing.

2. "Show me" is used with a grouped or time-based analytical request.

Examples:

"Show me monthly revenue."
→ visualization=true

"Show me profit by region."
→ visualization=true

"What is the average profit?"
→ visualization=false

CHART TYPES

Time series:
→ line

Categorical comparison:
→ bar

Ranking:
→ bar

Part-to-whole:
→ pie

Numeric relationship:
→ scatter

IMPORTANT

Use the actual dataset column names when known.

For this dataset, examples include:

order_id
order_date
region
category
customer_segment
quantity
unit_price
discount
revenue
cost
profit

Do not invent column names.

Choose the minimum operations necessary.

MULTI-OPERATION QUERIES

When a user asks for multiple analytical tasks in one question,
create multiple operations when necessary.

Example:

"Which region has the highest profit and how does its revenue
trend over time?"

This requires:

1. Identify/rank the region with the highest profit.
2. Analyze revenue over time using trend_data.

The plan should contain both operations.

Do NOT use filter_dataset to connect the result of one operation
to another unless the user explicitly asks to filter rows.

For questions containing "and", carefully determine whether
multiple independent analytical operations are required.

Example plan:

{
  "operations": [
    {
      "name": "rank_dataset",
      "column": "profit",
      "ascending": false,
      "limit": 1
    },
    {
      "name": "trend_data",
      "date_column": "order_date",
      "metric": "revenue",
      "aggregation": "sum",
      "frequency": "month"
    }
  ],
  "visualization": true,
  "chart_type": "line"
}

Return JSON exactly in this shape:

{
  "operations": [
    {
      "name": "operation_name",
      "column": null,
      "columns": null,
      "metric": null,
      "group_by": null,
      "operator": null,
      "value": null,
      "ascending": false,
      "limit": null,
      "date_column": null,
      "aggregation": null,
      "frequency": null
    }
  ],
  "visualization": false,
  "chart_type": null
}
"""


RETRY_PROMPT = """
Your previous response was not a valid Nexlytics analysis plan.

Return ONLY valid JSON matching the required AnalysisPlan schema.

Do not include markdown.
Do not include explanations.
Do not include comments.

User query:
"""


def _extract_json(content: str) -> dict:
    content = content.strip()

    if content.startswith("```"):
        lines = content.splitlines()

        if lines:
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        content = "\n".join(lines).strip()

    start = content.find("{")
    end = content.rfind("}")

    if start == -1 or end == -1:
        raise ValueError(
            "Planner did not return valid JSON."
        )

    return json.loads(
        content[start:end + 1]
    )


def _normalize_plan(data: dict) -> dict:
    visualization = data.get(
        "visualization"
    )

    if isinstance(
        visualization,
        str,
    ):
        data["visualization"] = (
            visualization.strip().lower()
            == "true"
        )

    return data


def _validate_plan(
    content: str,
) -> AnalysisPlan:

    data = _extract_json(content)

    data = _normalize_plan(data)

    return AnalysisPlan.model_validate(
        data
    )

class Planner:

    def _chat(
        self,
        messages: list[dict[str, str]],
        runtime_trace=None,
    ) -> str:

        response = llm_provider.chat(
            messages=messages,
            runtime_trace=runtime_trace,
        )

        return (
            response.choices[0]
            .message
            .content
            or ""
        )

    def plan(
        self,
        user_query: str,
        runtime_trace=None,
    ) -> AnalysisPlan:

        messages = [
            {
                "role": "system",
                "content": PLANNER_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_query,
            },
        ]

        content = self._chat(
            messages,
            runtime_trace=runtime_trace,
        )

        try:
            return _validate_plan(
                content
            )

        except (
            json.JSONDecodeError,
            ValidationError,
            ValueError,
        ) as first_error:

            retry_messages = [
                {
                    "role": "system",
                    "content": (
                        PLANNER_SYSTEM_PROMPT
                        + "\n\n"
                        + RETRY_PROMPT
                    ),
                },
                {
                    "role": "user",
                    "content": user_query,
                },
            ]

            try:
                retry_content = self._chat(
                    retry_messages,
                    runtime_trace=runtime_trace,
                )

                return _validate_plan(
                    retry_content
                )

            except (
                json.JSONDecodeError,
                ValidationError,
                ValueError,
            ) as retry_error:

                raise ValueError(
                    "Unable to create a valid "
                    "analysis plan after retry: "
                    f"{retry_error}"
                ) from first_error

planner = Planner()