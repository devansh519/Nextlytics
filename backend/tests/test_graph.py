from backend.app.llm.graph.graph import analyst_graph


def test_graph_exists():

    assert analyst_graph is not None


def test_graph_state():

    result = analyst_graph.invoke(
        {
            "dataset_id": "test-dataset",
            "user_query": "What is the average profit?",
        }
    )

    assert result["dataset_id"] == "test-dataset"
    assert result["user_query"] == (
        "What is the average profit?"
    )