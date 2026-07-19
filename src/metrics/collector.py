"""Prometheus metric definitions."""

from prometheus_client import Counter, Gauge, Histogram

REQUEST_COUNT = Counter(
    "sourcelock_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "sourcelock_request_latency_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

INGEST_DURATION = Histogram(
    "sourcelock_ingest_duration_seconds",
    "Document ingestion duration",
    ["doc_type"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

EMBEDDING_DURATION = Histogram(
    "sourcelock_embedding_duration_seconds",
    "Embedding generation duration",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
)

RETRIEVAL_LATENCY = Histogram(
    "sourcelock_retrieval_latency_seconds",
    "Hybrid retrieval latency",
    ["backend"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
)

RERANK_LATENCY = Histogram(
    "sourcelock_rerank_latency_seconds",
    "Cross-encoder reranking latency",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
)

GENERATION_LATENCY = Histogram(
    "sourcelock_generation_latency_seconds",
    "LLM generation latency",
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

ACTIVE_REQUESTS = Gauge(
    "sourcelock_active_requests",
    "Number of active requests",
)
