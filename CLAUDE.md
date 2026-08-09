# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SourceLock is an enterprise hybrid RAG system that combines Elasticsearch (BM25) and Qdrant (dense embeddings) for document search, using Reciprocal Rank Fusion, cross-encoder reranking, and LLM generation with per-sentence citations.

## Development Commands

### Running the application

```bash
# Local development
python main.py

# Docker (recommended for full stack)
docker compose up -d
# Services: API (8000), Elasticsearch (9200), Qdrant (6333), Prometheus (9090), Grafana (3000)
```

### Testing

```bash
# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_api.py -v

# Run specific test
pytest tests/test_api.py::test_search_endpoint -v
```

### Linting and Formatting

```bash
# Check code
ruff check src/ tests/

# Format code
ruff format src/ tests/
```

### CLI Usage

```bash
# Ingest a file or directory
python -m src.cli ingest path/to/file.md
python -m src.cli ingest path/to/directory/

# Search (returns chunks without LLM generation)
python -m src.cli search "your query" --no-generate

# Full search with LLM answer
python -m src.cli search "your query" --top-k 5
```

## Architecture

### Hybrid Search Pipeline

1. **Query** → Parallel execution:
   - Elasticsearch BM25 search (keyword matching)
   - Qdrant dense vector search (semantic similarity)
2. **Reciprocal Rank Fusion** → Merges both result sets with `1/(k + rank)` scoring (k=60)
3. **Cross-encoder Reranking** → Re-scores top candidates for relevance
4. **LLM Generation** → Produces answer with `[N]` citations mapped to source chunks

### Ingestion Pipeline

1. **File upload** → Saved to `uploads/` directory
2. **Content extraction** → Type-aware (PDF, Markdown, Code, Plain text)
3. **Chunking** → Semantic chunking based on document type (configurable size/overlap)
4. **Embedding** → BGE model generates dense vectors
5. **Dual indexing** → Parallel writes to Elasticsearch (BM25) and Qdrant (dense)

### Authentication Flow

- JWT tokens (access + refresh) for user sessions
- API keys for service-to-service (format: `key:role` in `SOURCELOCK_API_KEYS`)
- Role-based access: `admin` > `editor` > `reader`
- Auth can be disabled entirely with `SOURCELOCK_AUTH_ENABLED=false`

## Key Patterns

### Configuration

All environment variables use the `SOURCELOCK_` prefix. Settings are loaded via `pydantic-settings` in `src/config.py`. The `Settings` class defines defaults and types.

### Lazy Model Loading

Embedding models and rerankers are loaded on first use, not at import time. This speeds up startup and reduces memory for processes that don't need them (e.g., CLI, tests).

### Type-Aware Chunking

The chunker (`src/chunking/chunker.py`) uses different strategies based on `DocType`:
- `code`: Preserves function/class boundaries
- `markdown`: Respects heading structure
- `html`: Parses DOM structure
- `pdf`, `plain`: Sliding window with overlap

File types are detected by extension in `pipeline.py` via `EXTENSION_MAP`.

### Async Patterns

- FastAPI endpoints are async
- Elasticsearch client is async (`AsyncElasticsearch`)
- Qdrant operations are sync, wrapped in `asyncio.to_thread()`
- Both BM25 and dense searches run in parallel via `asyncio.gather()`

### Database

SQLAlchemy ORM models in `src/db/models.py`. Currently supports:
- SQLite (dev): `sqlite:///data/sourcelock.db`
- PostgreSQL (prod): Set via `SOURCELOCK_DATABASE_URL`

Database is initialized in app lifespan on startup via `src/db.init_db()`.

### Error Handling

Structured error responses defined in `src/errors/models.py`. Global exception handlers registered in `src/errors/handlers.py` convert exceptions to consistent JSON format with error codes.

### Metrics

Prometheus metrics exposed at `/metrics`:
- `sourcelock_active_requests`: Gauge of in-flight requests
- `sourcelock_request_count`: Counter with labels (method, endpoint, status)
- `sourcelock_request_latency`: Histogram of response times

Metrics defined in `src/metrics/collector.py`.

## Testing

Test files mirror source structure. Key test utilities:
- `httpx.AsyncClient` for API testing
- `pytest-asyncio` for async test functions
- Mock Elasticsearch/Qdrant clients where needed
- Auth tests create real JWT tokens and verify role enforcement

Run tests with Elasticsearch and Qdrant running locally, or they'll use mocked backends.

## Deployment

### Docker Compose

Full stack with all dependencies. The `api` service waits for Elasticsearch and Qdrant health checks before starting.

### Kubernetes

Manifests in `deploy/kubernetes/`:
- `api-deployment.yaml`: API server with resource limits
- `service.yaml`: ClusterIP service
- `hpa.yaml`: Horizontal Pod Autoscaler
- `configmap.yaml`: Non-sensitive configuration
- `secrets.yaml`: Template for sensitive values (JWT secret, API keys, LLM keys)

## Common Tasks

### Adding a New Document Type

1. Add extension to `EXTENSION_MAP` in `src/pipeline.py`
2. Add corresponding `DocType` enum value in `src/models.py`
3. Implement chunking strategy in `src/chunking/chunker.py`

### Changing the LLM Provider

Set `SOURCELOCK_LLM_PROVIDER` to `anthropic` or `openai`, then provide the corresponding API key. Generation logic in `src/generation/llm.py` handles both.

### Adjusting Retrieval Quality

- Increase `SOURCELOCK_BM25_TOP_K` and `SOURCELOCK_DENSE_TOP_K` to retrieve more candidates
- Increase `SOURCELOCK_RERANKER_TOP_K` to rerank more results
- Adjust `SOURCELOCK_FINAL_TOP_K` for number of chunks sent to LLM
- Trade-off: more chunks = better recall but higher latency/cost

### Adding a New Endpoint

1. Define Pydantic request/response models in `src/models.py`
2. Add route in `src/app.py` with appropriate `require_role()` dependency
3. Add corresponding test in `tests/test_api.py`
4. Update rate limit categories in `src/rate_limit.py` if needed

## Important Notes

- The ingestion pipeline assigns a deterministic 12-char doc_id: `sha256(filename:content)[:12]`
- Citations in LLM answers use `[N]` format where N is 1-indexed chunk position
- RRF constant k=60 is tuned for this use case; changing it affects fusion behavior
- Health endpoints (`/health`, `/ready`, `/live`, `/metrics`) deliberately bypass authentication
- The reranker model loads ~100MB into memory on first use
