"""Pydantic models for SourceLock."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class DocType(str, Enum):
    """Document type for chunking strategy selection."""

    markdown = "markdown"
    pdf = "pdf"
    plain = "plain"
    code = "code"
    html = "html"


class Chunk(BaseModel):
    """A chunk of text from a document."""

    id: str
    doc_id: str
    content: str
    metadata: dict = Field(default_factory=dict)
    doc_type: DocType = DocType.plain
    chunk_index: int = 0

    # Populated after indexing
    bm25_score: float | None = None
    dense_score: float | None = None
    fused_score: float | None = None
    reranked_score: float | None = None


class Document(BaseModel):
    """An ingested document."""

    id: str
    filename: str
    doc_type: DocType
    content: str
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    chunk_count: int = 0


class SearchQuery(BaseModel):
    """A search query."""

    query: str
    top_k: int = 5
    doc_types: list[DocType] | None = None
    doc_ids: list[str] | None = None


class Citation(BaseModel):
    """A citation linking an answer claim to a source chunk."""

    claim: str
    chunk_id: str
    doc_id: str
    filename: str
    chunk_content: str
    score: float


class SearchResponse(BaseModel):
    """Response from the search endpoint."""

    query: str
    answer: str
    citations: list[Citation]
    chunks_used: int
    latency_ms: float


class IngestResponse(BaseModel):
    """Response from the ingest endpoint."""

    doc_id: str
    filename: str
    chunk_count: int
    message: str
