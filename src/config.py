"""SourceLock configuration."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "SourceLock"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # Elasticsearch (BM25)
    es_url: str = "http://localhost:9200"
    es_index: str = "sourcelock_chunks"
    es_api_key: str | None = None

    # Qdrant (dense embeddings)
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "sourcelock_chunks"

    # Embedding model
    embedding_model: str = "BAAI/bge-base-en-v1.5"
    embedding_dimension: int = 768

    # Reranker model
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    reranker_top_k: int = 20

    # LLM for generation
    llm_provider: str = "anthropic"  # or "openai"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-20250514"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o"

    # Chunking
    chunk_size: int = 512
    chunk_overlap: int = 64

    # Retrieval
    bm25_top_k: int = 30
    dense_top_k: int = 30
    fused_top_k: int = 20
    final_top_k: int = 5

    # Storage
    upload_dir: Path = Path("uploads")
    max_upload_size_mb: int = 50

    # Database
    database_url: str = "sqlite:///data/sourcelock.db"

    # Authentication
    auth_enabled: bool = True
    jwt_secret_key: str = "change-me-in-production-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # API Keys (service-to-service)
    api_keys: str = ""  # comma-separated: key1:role1,key2:role2

    # Rate limiting
    rate_limit_search: int = 100  # per minute
    rate_limit_ingest: int = 10
    rate_limit_delete: int = 5

    # CORS
    cors_origins: str = "*"  # comma-separated origins

    model_config = {"env_prefix": "SOURCELOCK_"}


settings = Settings()
