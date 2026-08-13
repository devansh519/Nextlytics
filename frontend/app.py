import base64
import json

import streamlit as st

import styles
from api_client import (
    NexlyticsAPIError,
    QueryResult,
    run_query,
    upload_dataset,
)
from config import APP_TAGLINE, APP_TITLE


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="✦",
    layout="centered",
)

styles.inject(st)


def init_state():
    st.session_state.setdefault("dataset", None)
    st.session_state.setdefault("history", [])


init_state()


def render_header():
    st.markdown(
        f'<div class="nx-header">'
        f'<h1>{APP_TITLE}</h1>'
        f'<p>{APP_TAGLINE}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_dataset():
    st.markdown(
        '<div class="nx-section-label">DATASET</div>',
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Upload a CSV dataset",
        type=["csv"],
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        current = st.session_state.dataset

        if (
            current is None
            or current.filename != uploaded_file.name
        ):
            with st.spinner("Uploading dataset..."):
                try:
                    result = upload_dataset(uploaded_file)

                    st.session_state.dataset = result
                    st.session_state.history = []

                    st.rerun()

                except NexlyticsAPIError as exc:
                    st.error(str(exc))

    dataset = st.session_state.dataset

    if dataset is None:
        st.markdown(
            '<div class="nx-upload-hint">'
            'Upload a CSV to start analyzing your data.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    meta = []

    if dataset.rows is not None:
        meta.append(f"{dataset.rows:,} rows")

    if dataset.columns:
        meta.append(f"{len(dataset.columns)} columns")

    meta_text = " · ".join(meta) if meta else "Ready"

    st.markdown(
        f'<div class="nx-dataset-status">'
        f'<div class="nx-dataset-dot"></div>'
        f'<div class="nx-dataset-info">'
        f'<span class="nx-dataset-name">{dataset.filename}</span>'
        f'<span class="nx-dataset-meta">{meta_text}</span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_operation_icon(status):
    status = (status or "").lower()

    if status in (
        "success",
        "done",
        "complete",
        "completed",
    ):
        return '<span class="nx-op-icon-success">●</span>'

    if status in ("error", "failed"):
        return '<span class="nx-op-icon-error">●</span>'

    return '<span class="nx-op-icon-running">●</span>'


def render_operations(operations):
    if not operations:
        st.caption("No operation trace was returned.")
        return

    for operation in operations:
        icon = render_operation_icon(operation.status)

        detail = ""

        if operation.detail:
            detail = (
                f'<span class="nx-op-detail">'
                f' — {operation.detail}'
                f'</span>'
            )

        st.markdown(
            f'<div class="nx-op-row">'
            f'{icon}'
            f'<span class="nx-op-name">'
            f'{operation.name}'
            f'</span>'
            f'{detail}'
            f'</div>',
            unsafe_allow_html=True,
        )


def render_charts(charts):
    for chart in charts:
        if chart.title:
            st.caption(chart.title)

        try:
            if (
                chart.kind == "image_base64"
                and chart.data
            ):
                image_bytes = base64.b64decode(
                    chart.data
                )

                st.image(
                    image_bytes,
                    use_container_width=True,
                )

            elif (
                chart.kind == "plotly"
                and chart.data
            ):
                import plotly.graph_objects as go

                figure_dict = (
                    chart.data
                    if isinstance(chart.data, dict)
                    else json.loads(chart.data)
                )

                st.plotly_chart(
                    go.Figure(figure_dict),
                    use_container_width=True,
                )

            else:
                st.caption(
                    "Chart returned in an unrecognized format."
                )

        except Exception:
            st.caption("Couldn't render this chart.")


def render_user_message(query):
    st.markdown(
        '<div class="nx-chat-user-label">You</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="nx-chat-user">{query}</div>',
        unsafe_allow_html=True,
    )


def render_assistant_message(result: QueryResult):
    st.markdown(
        '<div class="nx-chat-assistant-label">'
        'Nexlytics'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="nx-chat-assistant">',
        unsafe_allow_html=True,
    )

    st.markdown(result.answer)

    if result.charts:
        render_charts(result.charts)

    st.markdown(
        '</div>',
        unsafe_allow_html=True,
    )

    with st.expander(
        "Agent execution",
        expanded=False,
    ):
        render_operations(result.operations)


def render_chat_history():
    if not st.session_state.history:
        st.markdown(
            '<div class="nx-empty-chat">'
            '<div class="nx-empty-icon">✦</div>'
            '<h3>Ask anything about your data</h3>'
            '<p>'
            'Upload a dataset and start exploring '
            'it using natural language.'
            '</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    for turn in st.session_state.history:
        render_user_message(turn["query"])
        render_assistant_message(turn["result"])


def render_chat_input():
    st.markdown(
        '<div class="nx-chat-input-label">'
        'ASK NEXLYTICS'
        '</div>',
        unsafe_allow_html=True,
    )

    query = st.text_area(
        "Ask Nexlytics",
        placeholder="Ask anything about your dataset...",
        label_visibility="collapsed",
        height=100,
        key="query_input",
    )

    _, button_column = st.columns([5, 1])

    with button_column:
        analyze_clicked = st.button(
            "Analyze",
            use_container_width=True,
        )

    if not analyze_clicked:
        return

    dataset = st.session_state.dataset

    if dataset is None:
        st.warning("Upload a dataset first.")
        return

    if not query.strip():
        st.warning("Type a question first.")
        return

    with st.spinner("Nexlytics is analyzing..."):
        try:
            result = run_query(
                dataset.dataset_id,
                query.strip(),
            )

            st.session_state.history.append(
                {
                    "query": query.strip(),
                    "result": result,
                }
            )

            st.rerun()

        except NexlyticsAPIError as exc:
            st.error(str(exc))


render_header()
render_dataset()
st.divider()
render_chat_history()
st.divider()
render_chat_input()