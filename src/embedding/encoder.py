"""Dense embedding generation using sentence-transformers."""

from __future__ import annotations

import numpy as np

from src.config import settings

_model = None


def get_model():
    """Lazy-load the embedding model."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embed_chunks(texts: list[str]) -> np.ndarray:
    """Embed a list of texts into dense vectors."""
    model = get_model()
    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=64,
    )
    return embeddings.astype(np.float32)


def embed_query(query: str) -> np.ndarray:
    """Embed a single query."""
    model = get_model()
    embedding = model.encode(
        [query],
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return embedding[0].astype(np.float32)
