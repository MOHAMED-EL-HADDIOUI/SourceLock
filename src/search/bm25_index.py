"""Elasticsearch BM25 indexing and search."""

import logging

from elasticsearch import AsyncElasticsearch

from src.config import settings
from src.resilience import retry_async

logger = logging.getLogger(__name__)

_client: AsyncElasticsearch | None = None


async def get_client() -> AsyncElasticsearch:
    global _client
    if _client is None:
        _client = AsyncElasticsearch(
            settings.es_url,
            api_key=settings.es_api_key,
            request_timeout=30,
        )
    return _client


@retry_async(max_attempts=3, base_delay=0.5, exceptions=(Exception,))
async def ensure_index():
    client = await get_client()
    exists = await client.indices.exists(index=settings.es_index)
    if not exists:
        await client.indices.create(
            index=settings.es_index,
            body={
                "settings": {"number_of_shards": 1, "number_of_replicas": 0},
                "mappings": {
                    "properties": {
                        "content": {"type": "text"},
                        "doc_id": {"type": "keyword"},
                        "chunk_id": {"type": "keyword"},
                        "filename": {"type": "keyword"},
                        "doc_type": {"type": "keyword"},
                        "chunk_index": {"type": "integer"},
                    }
                },
            },
        )


async def index_chunks(chunks: list[dict]):
    client = await get_client()
    actions = []
    for chunk in chunks:
        actions.append({"index": {"_index": settings.es_index, "_id": chunk["chunk_id"]}})
        actions.append(
            {
                "content": chunk["content"],
                "doc_id": chunk["doc_id"],
                "chunk_id": chunk["chunk_id"],
                "filename": chunk.get("filename", ""),
                "doc_type": chunk.get("doc_type", "plain"),
                "chunk_index": chunk.get("chunk_index", 0),
            }
        )
    if actions:
        await client.bulk(operations=actions, refresh="wait_for")


async def search_bm25(query: str, top_k: int = 30, doc_ids: list[str] | None = None) -> list[dict]:
    client = await get_client()
    body = {
        "query": {"match": {"content": {"query": query, "operator": "and"}}},
        "size": top_k,
        "_source": ["content", "doc_id", "chunk_id", "filename", "doc_type", "chunk_index"],
    }
    if doc_ids:
        body["query"] = {
            "bool": {
                "must": [body["query"]],
                "filter": [{"terms": {"doc_id": doc_ids}}],
            }
        }
    resp = await client.search(index=settings.es_index, body=body)
    return [
        {
            "chunk_id": h["_source"]["chunk_id"],
            "doc_id": h["_source"]["doc_id"],
            "filename": h["_source"]["filename"],
            "content": h["_source"]["content"],
            "doc_type": h["_source"]["doc_type"],
            "chunk_index": h["_source"]["chunk_index"],
            "bm25_score": h["_score"],
        }
        for h in resp["hits"]["hits"]
    ]


async def delete_by_doc_id(doc_id: str):
    client = await get_client()
    await client.delete_by_query(
        index=settings.es_index,
        body={"query": {"term": {"doc_id": doc_id}}},
        refresh="wait_for",
    )


async def close():
    global _client
    if _client:
        await _client.close()
        _client = None
