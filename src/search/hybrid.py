"""Hybrid search with Reciprocal Rank Fusion."""

import asyncio
import logging
import time

from src.config import settings
from src.embedding.encoder import embed_query
from src.search import bm25_index, dense_index

logger = logging.getLogger(__name__)
RRF_K = 60


def reciprocal_rank_fusion(ranked_lists: list[list[dict]], k: int = RRF_K) -> list[dict]:
    scores: dict[str, float] = {}
    chunk_map: dict[str, dict] = {}
    for ranked_list in ranked_lists:
        for rank, item in enumerate(ranked_list):
            cid = item["chunk_id"]
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank + 1)
            if cid not in chunk_map:
                chunk_map[cid] = item
    merged = [{**chunk_map[cid], "fused_score": score} for cid, score in scores.items()]
    merged.sort(key=lambda x: x["fused_score"], reverse=True)
    return merged


async def hybrid_search(
    query: str, top_k: int | None = None, doc_ids: list[str] | None = None
) -> list[dict]:
    start = time.monotonic()
    top_k = top_k or settings.fused_top_k
    query_vector = embed_query(query).tolist()
    bm25_task = bm25_index.search_bm25(query, top_k=settings.bm25_top_k, doc_ids=doc_ids)
    dense_task = asyncio.to_thread(
        dense_index.search_dense, query_vector, settings.dense_top_k, doc_ids
    )
    bm25_results, dense_results = await asyncio.gather(bm25_task, dense_task)
    fused = reciprocal_rank_fusion([bm25_results, dense_results])
    elapsed = (time.monotonic() - start) * 1000
    logger.info(
        "Hybrid search: bm25=%d, dense=%d, fused=%d (%.0fms)",
        len(bm25_results),
        len(dense_results),
        len(fused),
        elapsed,
    )
    return fused[:top_k]
