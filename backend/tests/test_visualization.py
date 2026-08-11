from plotly.graph_objects import Figure

from backend.app.visualization.charts import (
    create_bar_chart,
    create_line_chart,
    create_scatter_chart,
    create_pie_chart,
)


DATA = [
    {"region": "North", "profit": 62000},
    {"region": "South", "profit": 51000},
    {"region": "East", "profit": 44000},
]


def test_create_bar_chart():

    figure = create_bar_chart(
        data=DATA,
        x="region",
        y="profit",
        title="Profit by Region",
    )

    assert isinstance(figure, Figure)
    assert len(figure.data) > 0


def test_create_line_chart():

    data = [
        {"month": "Jan", "revenue": 100},
        {"month": "Feb", "revenue": 150},
        {"month": "Mar", "revenue": 120},
    ]

    figure = create_line_chart(
        data=data,
        x="month",
        y="revenue",
        title="Monthly Revenue",
    )

    assert isinstance(figure, Figure)
    assert len(figure.data) > 0


def test_create_scatter_chart():

    data = [
        {"revenue": 100, "profit": 20},
        {"revenue": 200, "profit": 50},
        {"revenue": 300, "profit": 80},
    ]

    figure = create_scatter_chart(
        data=data,
        x="revenue",
        y="profit",
        title="Revenue vs Profit",
    )

    assert isinstance(figure, Figure)
    assert len(figure.data) > 0


def test_create_pie_chart():

    figure = create_pie_chart(
        data=DATA,
        names="region",
        values="profit",
        title="Profit Distribution",
    )

    assert isinstance(figure, Figure)
    assert len(figure.data) > 0


def test_bar_chart_invalid_column():

    try:
        create_bar_chart(
            data=DATA,
            x="invalid",
            y="profit",
        )
    except ValueError:
        assert True
    else:
        assert False