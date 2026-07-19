"""Tests for reranker scoring."""

from unittest.mock import MagicMock, patch


def test_rerank_sorts_by_score():
    mock_chunks = [
        {"chunk_id": "c1", "content": "irrelevant", "doc_id": "d1"},
        {"chunk_id": "c2", "content": "very relevant", "doc_id": "d1"},
        {"chunk_id": "c3", "content": "somewhat", "doc_id": "d1"},
    ]
    with patch("src.search.reranker._get_reranker") as mock_get:
        mock_model = MagicMock()
        mock_model.predict.return_value = [0.1, 0.9, 0.5]
        mock_get.return_value = mock_model
        from src.search.reranker import rerank

        result = rerank("query", mock_chunks, top_k=3)
        assert result[0]["chunk_id"] == "c2"
        assert result[0]["reranked_score"] == 0.9


def test_rerank_empty_input():
    from src.search.reranker import rerank

    result = rerank("query", [])
    assert result == []


def test_rerank_limits_output():
    mock_chunks = [{"chunk_id": f"c{i}", "content": f"text {i}", "doc_id": "d1"} for i in range(10)]
    with patch("src.search.reranker._get_reranker") as mock_get:
        mock_model = MagicMock()
        mock_model.predict.return_value = list(range(10, 0, -1))
        mock_get.return_value = mock_model
        from src.search.reranker import rerank

        result = rerank("query", mock_chunks, top_k=3)
        assert len(result) == 3
