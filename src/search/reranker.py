"""Cross-encoder reranking stage."""

import logging
import time

from src.config import settings

logger = logging.getLogger(__name__)
_reranker = None


def _get_reranker():
    global _reranker
    if _reranker is None:
        from sentence_transformers import CrossEncoder

        _reranker = CrossEncoder(settings.reranker_model)
    return _reranker


def rerank(query: str, chunks: list[dict], top_k: int | None = None) -> list[dict]:
    if not chunks:
        return []
    top_k = top_k or settings.final_top_k
    start = time.monotonic()
    reranker = _get_reranker()
    pairs = [(query, chunk["content"]) for chunk in chunks]
    scores = reranker.predict(pairs)
    for chunk, score in zip(chunks, scores, strict=False):
        chunk["reranked_score"] = float(score)
    chunks.sort(key=lambda x: x["reranked_score"], reverse=True)
    elapsed = (time.monotonic() - start) * 1000
    logger.info("Reranked %d chunks -> %d (%.0fms)", len(scores), len(chunks[:top_k]), elapsed)
    return chunks[:top_k]
