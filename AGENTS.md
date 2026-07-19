# AGENTS.md — SourceLock

## What is this

Enterprise hybrid RAG search over internal documents: ingestion → dense (Qdrant) + BM25 (Elasticsearch) → RRF fusion → cross-encoder rerank → LLM generation with citations. Python/FastAPI.

## Quick commands

```bash
# Install
pip install -e ".[dev]"

# Run
python main.py

# Lint
ruff check src/ tests/
ruff format src/ tests/

# Tests (no external services needed)
pytest tests/ -v
pytest tests/test_chunking.py -v
pytest tests/test_evaluation.py -v

# Ingest via CLI
python -m src.cli ingest <path>
python -m src.cli search "<query>" --top-k 5

# Docker
docker compose up --build
docker compose up -d elasticsearch qdrant
```

## Architecture

```
src/
    config.py          # Settings (SOURCELOCK_ env prefix)
    models.py          # Pydantic models
    pipeline.py        # Ingestion pipeline
    app.py             # FastAPI app
    cli.py             # CLI interface
    health.py          # Health/readiness/liveness probes
    rate_limit.py      # Per-IP rate limiting
    auth/              # JWT + RBAC + API keys
    security/          # Audit logging
    errors/            # Structured error responses
    metrics/           # Prometheus metrics
    db/                # SQLAlchemy (SQLite/PostgreSQL)
    evaluation/        # RAG evaluation metrics
    chunking/          # Type-aware chunking
    embedding/         # BGE embeddings
    search/            # ES + Qdrant + RRF + reranker
    generation/        # LLM with citations
```

## Key facts

- **65 tests**, all passing
- **0 lint errors** (ruff, line-length=100)
- **Auth required** on all endpoints except /health, /ready, /live, /metrics
- **Rate limits**: search=100/min, ingest=10/min, delete=5/min
- **Database**: SQLite (dev) / PostgreSQL (prod) via SQLAlchemy
- **Audit logging**: all auth + document events tracked
- **K8s ready**: deploy/kubernetes/ has Deployment, HPA, Service, Secrets

## Gotchas

- **Entrypoint**: `python main.py` (NOT `run.py`)
- **DB init**: tables created automatically on startup
- **Embedding model**: downloads on first use from HuggingFace
- **Reranker model**: lazy-loaded on first search
- **B008 lint**: FastAPI `Depends()` is standard pattern, noqa on those lines
