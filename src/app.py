"""SourceLock FastAPI application."""

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import generate_latest
from starlette.responses import Response

from src.auth.dependencies import require_role
from src.auth.models import Role, TokenData
from src.auth.router import router as auth_router
from src.config import settings
from src.errors import register_error_handlers
from src.generation import generate
from src.health import router as health_router
from src.metrics import ACTIVE_REQUESTS, REQUEST_COUNT, REQUEST_LATENCY
from src.models import Chunk, SearchQuery, SearchResponse
from src.pipeline import delete_document, ingest_directory, ingest_file
from src.rate_limit import RateLimitMiddleware
from src.search import bm25_index, dense_index
from src.search.hybrid import hybrid_search
from src.search.reranker import rerank

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # CRITICAL: Validate JWT secret before starting
    if settings.jwt_secret_key == "change-me-in-production-use-openssl-rand-hex-32":
        raise RuntimeError(
            "CRITICAL SECURITY ERROR: Default JWT secret detected. "
            "Set SOURCELOCK_JWT_SECRET_KEY environment variable to a secure random value. "
            "Generate one with: openssl rand -hex 32"
        )

    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    # Initialize database
    from src.db import init_db

    init_db()

    try:
        await bm25_index.ensure_index()
        await asyncio.to_thread(dense_index.ensure_collection)
    except Exception as e:
        logger.warning("Index init deferred: %s", e)
    yield
    await bm25_index.close()


app = FastAPI(
    title=settings.app_name,
    description="Hybrid RAG with reranking and citations",
    version="0.3.0",
    lifespan=lifespan,
)

# Middleware (order matters: last added = first executed)
app.add_middleware(RateLimitMiddleware)
origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Error handlers
register_error_handlers(app)

# Health routes (no auth required)
app.include_router(health_router)

# Auth routes
app.include_router(auth_router)


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(content=generate_latest(), media_type="text/plain")


@app.post("/ingest")
async def ingest_endpoint(
    file: UploadFile = File(),  # noqa: B008
    user: TokenData = Depends(require_role(Role.ADMIN, Role.EDITOR)),
):
    if not file.filename:
        return JSONResponse(
            status_code=400,
            content={"error": {"code": "BAD_REQUEST", "message": "No filename provided"}},
        )
    # Validate file size
    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        return JSONResponse(
            status_code=413,
            content={
                "error": {
                    "code": "PAYLOAD_TOO_LARGE",
                    "message": f"File exceeds {settings.max_upload_size_mb}MB limit",
                }
            },
        )
    save_path = settings.upload_dir / file.filename
    save_path.write_bytes(content)
    try:
        return await ingest_file(save_path)
    except ValueError as e:
        return JSONResponse(
            status_code=400, content={"error": {"code": "VALIDATION_ERROR", "message": str(e)}}
        )
    except Exception:
        logger.exception("Ingest failed")
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "INTERNAL_ERROR", "message": "Ingest failed"}},
        )


@app.post("/ingest/directory")
async def ingest_directory_endpoint(
    directory: str = Query(),
    user: TokenData = Depends(require_role(Role.ADMIN, Role.EDITOR)),
):
    dirpath = Path(directory)
    if not dirpath.is_dir():
        return JSONResponse(
            status_code=400,
            content={"error": {"code": "BAD_REQUEST", "message": f"Not a directory: {directory}"}},
        )
    return await ingest_directory(dirpath)


@app.post("/search", response_model=SearchResponse)
async def search_endpoint(
    query: SearchQuery,
    user: TokenData = Depends(require_role(Role.ADMIN, Role.EDITOR, Role.READER)),
):
    start = time.monotonic()
    ACTIVE_REQUESTS.inc()
    try:
        fused_chunks = await hybrid_search(
            query.query, top_k=settings.reranker_top_k, doc_ids=query.doc_ids
        )
        if not fused_chunks:
            elapsed = (time.monotonic() - start) * 1000
            return SearchResponse(
                query=query.query,
                answer="No relevant documents found.",
                citations=[],
                chunks_used=0,
                latency_ms=elapsed,
            )
        reranked = rerank(query.query, fused_chunks, top_k=query.top_k)
        chunk_objects = [
            Chunk(
                id=c["chunk_id"],
                doc_id=c["doc_id"],
                content=c["content"],
                metadata={
                    "filename": c.get("filename", ""),
                    "doc_type": c.get("doc_type", "plain"),
                    "chunk_index": c.get("chunk_index", 0),
                },
                reranked_score=c.get("reranked_score"),
            )
            for c in reranked
        ]
        answer, citations = await generate(query.query, chunk_objects)

        # AI Quality Metrics
        from src.evaluation.generation import citation_accuracy, faithfulness_score

        citation_acc, invalid_cites = citation_accuracy(answer, reranked)
        faith_score = faithfulness_score(answer, reranked)

        if invalid_cites:
            logger.warning(
                "Invalid citations detected: %s (query: %s)",
                invalid_cites, query.query[:50]
            )

        logger.info(
            "AI Quality | citation_accuracy=%.2f faithfulness=%.2f invalid_count=%d",
            citation_acc, faith_score, len(invalid_cites)
        )

        elapsed = (time.monotonic() - start) * 1000
        REQUEST_LATENCY.labels(method="POST", endpoint="/search").observe(elapsed / 1000)
        REQUEST_COUNT.labels(method="POST", endpoint="/search", status="200").inc()
        return SearchResponse(
            query=query.query,
            answer=answer,
            citations=citations,
            chunks_used=len(reranked),
            latency_ms=elapsed,
        )
    except Exception:
        REQUEST_COUNT.labels(method="POST", endpoint="/search", status="500").inc()
        raise
    finally:
        ACTIVE_REQUESTS.dec()


@app.delete("/documents/{doc_id}")
async def delete_document_endpoint(
    doc_id: str,
    user: TokenData = Depends(require_role(Role.ADMIN, Role.EDITOR)),
):
    await delete_document(doc_id)
    return {"message": f"Deleted document {doc_id}"}


@app.get("/documents")
async def list_documents(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(50, ge=1, le=500, description="Results per page"),
    user: TokenData = Depends(require_role(Role.ADMIN, Role.EDITOR, Role.READER)),
):
    """List documents with pagination support."""
    client = await bm25_index.get_client()

    # Use composite aggregation with pagination for scalability
    offset = (page - 1) * limit
    resp = await client.search(
        index=settings.es_index,
        body={
            "size": 0,
            "aggs": {
                "docs": {
                    "composite": {
                        "size": limit,
                        "sources": [
                            {"doc_id": {"terms": {"field": "doc_id"}}}
                        ],
                        **({"after": {"doc_id": f"skip_{offset}"}} if offset > 0 else {})
                    },
                    "aggs": {
                        "chunk_count": {"value_count": {"field": "doc_id"}}
                    }
                }
            }
        },
    )

    buckets = resp["aggregations"]["docs"]["buckets"]
    return {
        "documents": [
            {"doc_id": b["key"]["doc_id"], "chunk_count": b["doc_count"]}
            for b in buckets
        ],
        "page": page,
        "limit": limit,
        "count": len(buckets),
        "has_more": len(buckets) == limit
    }
