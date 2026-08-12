<p align="center">
  <img src="assets/logo.svg" alt="SourceLock Logo" width="128" height="128">
</p>

<h1 align="center">SourceLock</h1>

<p align="center">
  Enterprise hybrid RAG search over internal documents with reranking and citations.
</p>

<p align="center">
  <a href="https://github.com/MOHAMED-EL-HADDIOUI/SourceLock"><img src="https://img.shields.io/badge/GitHub-SourceLock-181717?logo=github&logoColor=white" alt="GitHub"></a>
  <a href="https://www.linkedin.com/in/mohamed-el-haddioui-ba8ba8170/"><img src="https://img.shields.io/badge/LinkedIn-Mohamed%20El%20Haddioui-0A66C2?logo=linkedin&logoColor=white" alt="LinkedIn"></a>
</p>

<br>

## Architecture

```
Documents ──▶ Ingestion ──▶ Qdrant + Elasticsearch
                 │              (dense + BM25)
                 ▼
User Query ──▶ Auth ──▶ Rate Limit ──▶ Hybrid Search ──▶ RRF ──▶ Rerank ──▶ LLM + Citations
                 │                                                         │
                 ▼                                                         ▼
            JWT/API Key                                              Prometheus
```

## Quick Start

### Docker (recommended)

```bash
docker compose up -d
```

Services: API (8000), Elasticsearch (9200), Qdrant (6333), Prometheus (9090), Grafana (3000)

### Local development

```bash
pip install -e ".[dev]"
cp .env.example .env   # fill in values
python main.py
```

## API

All endpoints except `/health`, `/ready`, `/live`, `/metrics` require authentication.

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/ingest` | Editor/Admin | Upload a file |
| `POST` | `/ingest/directory` | Editor/Admin | Ingest directory |
| `POST` | `/search` | Reader+ | Full RAG pipeline |
| `GET` | `/documents` | Reader+ | List documents |
| `DELETE` | `/documents/{id}` | Editor/Admin | Delete document |
| `GET` | `/health` | None | Full health check |
| `GET` | `/ready` | None | Readiness probe |
| `GET` | `/live` | None | Liveness probe |
| `GET` | `/metrics` | None | Prometheus metrics |

### Authentication

```bash
# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "secret"}'

# Use token
curl -X POST http://localhost:8000/search \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query": "How does auth work?"}'
```

Roles: `admin`, `editor`, `reader`

## Configuration

All settings use `SOURCELOCK_` env prefix. See `.env.example` for full list.

Key settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `SOURCELOCK_AUTH_ENABLED` | `true` | Enable/disable auth |
| `SOURCELOCK_JWT_SECRET_KEY` | — | JWT signing key |
| `SOURCELOCK_RATE_LIMIT_SEARCH` | `100` | Search requests/min |
| `SOURCELOCK_RATE_LIMIT_INGEST` | `10` | Ingest requests/min |
| `SOURCELOCK_CORS_ORIGINS` | `*` | Allowed CORS origins |

## Project Structure

```
src/
├── config.py              # Settings (pydantic-settings)
├── models.py              # Pydantic schemas
├── app.py                 # FastAPI application
├── pipeline.py            # Ingestion pipeline
├── cli.py                 # CLI interface
├── health.py              # Health check endpoints
├── rate_limit.py          # Rate limiting middleware
├── auth/                  # Authentication & authorization
│   ├── models.py          # User, Role, Token models
│   ├── security.py        # JWT, password hashing, API keys
│   ├── dependencies.py    # FastAPI auth dependencies
│   └── router.py          # Auth API endpoints
├── errors/                # Structured error handling
│   ├── models.py          # ErrorResponse model
│   └── handlers.py        # Global exception handlers
├── metrics/               # Prometheus metrics
│   └── collector.py       # Metric definitions
├── chunking/
│   └── chunker.py         # Type-aware chunking
├── embedding/
│   └── encoder.py         # BGE embeddings
├── search/
│   ├── bm25_index.py      # Elasticsearch backend
│   ├── dense_index.py     # Qdrant backend
│   ├── hybrid.py          # Hybrid search + RRF
│   └── reranker.py        # Cross-encoder reranking
└── generation/
    └── llm.py             # LLM generation with citations
```

## Monitoring

- **Prometheus**: http://localhost:9090/metrics
- **Grafana**: http://localhost:3000 (admin/admin)
- **Metrics exposed**: request count, latency, ingest/embedding/retrieval/rerank/generation timing

## Tests

```bash
pytest tests/ -v
pytest tests/ --cov=src --cov-report=html
```

44 tests covering: API endpoints, auth, chunking, embedding, generation, hybrid search, pipeline, reranking.

## Development

```bash
ruff check src/ tests/
ruff format src/ tests/
```
