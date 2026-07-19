"""Tests for the embedding encoder."""

from unittest.mock import MagicMock, patch

import numpy as np


def test_embed_chunks_returns_array():
    mock_model = MagicMock()
    mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])

    with patch("src.embedding.encoder._model", mock_model):
        from src.embedding.encoder import embed_chunks

        result = embed_chunks(["hello", "world"])

    assert isinstance(result, np.ndarray)
    assert result.shape == (2, 3)
    assert result.dtype == np.float32


def test_embed_query_returns_vector():
    mock_model = MagicMock()
    mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3]])

    with patch("src.embedding.encoder._model", mock_model):
        from src.embedding.encoder import embed_query

        result = embed_query("test query")

    assert isinstance(result, np.ndarray)
    assert result.shape == (3,)


def test_embed_chunks_normalizes():
    mock_model = MagicMock()
    raw = np.array([[3.0, 4.0]])
    mock_model.encode.return_value = raw

    with patch("src.embedding.encoder._model", mock_model):
        from src.embedding.encoder import embed_chunks

        embed_chunks(["test"])

    # normalize_embeddings=True means the model handles normalization
    # but we verify the call was made with that flag
    mock_model.encode.assert_called_once()
    call_kwargs = mock_model.encode.call_args
    assert call_kwargs[1].get("normalize_embeddings") is True
