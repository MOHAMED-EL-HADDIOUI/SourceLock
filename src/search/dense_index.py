"""Qdrant dense vector indexing and search."""

import logging

from qdrant_client import QdrantClient
from qdrant_client import models as qm

from src.config import settings

logger = logging.getLogger(__name__)
_client: QdrantClient | None = None


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(url=settings.qdrant_url, timeout=30)
    return _client


def ensure_collection():
    client = get_client()
    collections = [c.name for c in client.get_collections().collections]
    if settings.qdrant_collection not in collections:
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=qm.VectorParams(
                size=settings.embedding_dimension,
                distance=qm.Distance.COSINE,
            ),
        )


def upsert_vectors(vectors: list[dict]):
    client = get_client()
    points = [qm.PointStruct(id=v["id"], vector=v["vector"], payload=v["payload"]) for v in vectors]
    if points:
        client.upsert(collection_name=settings.qdrant_collection, points=points)


def search_dense(
    query_vector: list[float],
    top_k: int = 30,
    doc_ids: list[str] | None = None,
) -> list[dict]:
    client = get_client()
    search_filter = None
    if doc_ids:
        search_filter = qm.Filter(
            must=[qm.FieldCondition(key="doc_id", match=qm.MatchAny(any=doc_ids))]
        )
    results = client.search(
        collection_name=settings.qdrant_collection,
        query_vector=query_vector,
        limit=top_k,
        query_filter=search_filter,
    )
    return [
        {
            "chunk_id": hit.id,
            "doc_id": (hit.payload or {}).get("doc_id", ""),
            "filename": (hit.payload or {}).get("filename", ""),
            "content": (hit.payload or {}).get("content", ""),
            "doc_type": (hit.payload or {}).get("doc_type", "plain"),
            "chunk_index": (hit.payload or {}).get("chunk_index", 0),
            "dense_score": hit.score,
        }
        for hit in results
    ]


def delete_by_doc_id(doc_id: str):
    client = get_client()
    client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=qm.FilterSelector(
            filter=qm.Filter(
                must=[qm.FieldCondition(key="doc_id", match=qm.MatchValue(value=doc_id))]
            )
        ),
    )
