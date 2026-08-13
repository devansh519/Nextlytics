from typing import Any, Callable

from ..tools.analytics_tools import analytics_tools


TOOL_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "aggregate_data": analytics_tools.aggregate_data,
    "describe_data": analytics_tools.describe_data,
    "filter_dataset": analytics_tools.filter_dataset,
    "rank_dataset": analytics_tools.rank_dataset,
    "trend_data": analytics_tools.trend_data,
}