from typing import Any

import plotly.graph_objects as go

from ..schemas.common import AnalyticsResult
from ..schemas.visualization import ChartResult
from ..visualization.charts import (
    create_bar_chart,
    create_line_chart,
    create_pie_chart,
    create_scatter_chart,
)


class VisualizationTools:

    def create_chart(
        self,
        analytics_result: AnalyticsResult,
        chart_type: str,
        x: str,
        y: str,
        title: str | None = None,
    ) -> ChartResult:

        data = analytics_result.data

        if not data:
            raise ValueError(
                "Cannot create a chart from empty data."
            )

        chart_creators = {
            "bar": create_bar_chart,
            "line": create_line_chart,
            "scatter": create_scatter_chart,
        }

        if chart_type == "pie":

            figure = create_pie_chart(
                data=data,
                names=x,
                values=y,
                title=title,
            )

        else:

            creator = chart_creators.get(chart_type)

            if creator is None:
                raise ValueError(
                    f"Unsupported chart type: {chart_type}"
                )

            figure = creator(
                data=data,
                x=x,
                y=y,
                title=title,
            )

        return self._build_chart_result(
            figure=figure,
            analytics_result=analytics_result,
            chart_type=chart_type,
        )

    def _build_chart_result(
        self,
        figure: go.Figure,
        analytics_result: AnalyticsResult,
        chart_type: str,
    ) -> ChartResult:

        return ChartResult(
            chart_type=chart_type,
            figure=figure.to_dict(),
            metadata={
                "operation": analytics_result.operation,
                "dataset_id": analytics_result.metadata.get(
                    "dataset_id"
                ),
            },
        )


visualization_tools = VisualizationTools()