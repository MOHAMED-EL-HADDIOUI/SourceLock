"""Health check endpoints."""

import asyncio
import time

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health():
    """Full health check with service status."""
    from src.search import bm25_index, dense_index

    services = {}
    overall = "healthy"

    try:
        es = await bm25_index.get_client()
        connected = await es.ping()
        services["elasticsearch"] = "healthy" if connected else "degraded"
        if not connected:
            overall = "degraded"
    except Exception:
        services["elasticsearch"] = "unhealthy"
        overall = "degraded"

    try:
        client = await asyncio.to_thread(dense_index.get_client)
        await asyncio.to_thread(client.get_collections)
        services["qdrant"] = "healthy"
    except Exception:
        services["qdrant"] = "unhealthy"
        overall = "degraded"

    # Check if embedding model is loaded (without triggering download)
    try:
        from src.embedding import encoder

        if encoder._model is not None:
            services["embedding_model"] = "loaded"
        else:
            services["embedding_model"] = "available"
    except Exception:
        services["embedding_model"] = "unavailable"

    return {"status": overall, "services": services}


@router.get("/ready")
async def readiness():
    """Readiness probe — are we ready to serve traffic?"""
    from src.search import bm25_index

    try:
        es = await bm25_index.get_client()
        if not await es.ping():
            return {"status": "not_ready", "reason": "elasticsearch unreachable"}
    except Exception:
        return {"status": "not_ready", "reason": "elasticsearch unreachable"}
    return {"status": "ready"}


@router.get("/live")
async def liveness():
    """Liveness probe — is the process alive?"""
    return {"status": "alive", "timestamp": time.time()}
