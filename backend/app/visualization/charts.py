from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def create_bar_chart(
    data: list[dict[str, Any]],
    x: str,
    y: str,
    title: str | None = None,
) -> go.Figure:

    df = pd.DataFrame(data)

    if x not in df.columns:
        raise ValueError(f"Column '{x}' not found.")

    if y not in df.columns:
        raise ValueError(f"Column '{y}' not found.")

    figure = px.bar(
        df,
        x=x,
        y=y,
        title=title,
    )

    return figure


def create_line_chart(
    data: list[dict[str, Any]],
    x: str,
    y: str,
    title: str | None = None,
) -> go.Figure:

    df = pd.DataFrame(data)

    if x not in df.columns:
        raise ValueError(f"Column '{x}' not found.")

    if y not in df.columns:
        raise ValueError(f"Column '{y}' not found.")

    figure = px.line(
        df,
        x=x,
        y=y,
        title=title,
        markers=True,
    )

    return figure


def create_scatter_chart(
    data: list[dict[str, Any]],
    x: str,
    y: str,
    title: str | None = None,
) -> go.Figure:

    df = pd.DataFrame(data)

    if x not in df.columns:
        raise ValueError(f"Column '{x}' not found.")

    if y not in df.columns:
        raise ValueError(f"Column '{y}' not found.")

    figure = px.scatter(
        df,
        x=x,
        y=y,
        title=title,
    )

    return figure


def create_pie_chart(
    data: list[dict[str, Any]],
    names: str,
    values: str,
    title: str | None = None,
) -> go.Figure:

    df = pd.DataFrame(data)

    if names not in df.columns:
        raise ValueError(
            f"Column '{names}' not found."
        )

    if values not in df.columns:
        raise ValueError(
            f"Column '{values}' not found."
        )

    figure = px.pie(
        df,
        names=names,
        values=values,
        title=title,
    )

    return figure