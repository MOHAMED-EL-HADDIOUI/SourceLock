"""End-to-end ingestion pipeline."""

import asyncio
import hashlib
import logging
import time
from pathlib import Path

from src.chunking.chunker import chunk_document
from src.config import settings
from src.embedding.encoder import embed_chunks
from src.models import DocType, IngestResponse
from src.search import bm25_index, dense_index

logger = logging.getLogger(__name__)

EXTENSION_MAP = {
    ".md": DocType.markdown,
    ".markdown": DocType.markdown,
    ".txt": DocType.plain,
    ".text": DocType.plain,
    ".py": DocType.code,
    ".js": DocType.code,
    ".ts": DocType.code,
    ".jsx": DocType.code,
    ".tsx": DocType.code,
    ".go": DocType.code,
    ".rs": DocType.code,
    ".java": DocType.code,
    ".c": DocType.code,
    ".cpp": DocType.code,
    ".h": DocType.code,
    ".html": DocType.html,
    ".htm": DocType.html,
    ".css": DocType.code,
    ".json": DocType.code,
    ".yaml": DocType.code,
    ".yml": DocType.code,
    ".toml": DocType.code,
    ".pdf": DocType.pdf,
}


def _detect_doc_type(filepath: Path) -> DocType:
    return EXTENSION_MAP.get(filepath.suffix.lower(), DocType.plain)


def _read_file(filepath: Path, doc_type: DocType) -> str:
    if doc_type == DocType.pdf:
        from pypdf import PdfReader

        reader = PdfReader(str(filepath))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    return filepath.read_text(encoding="utf-8", errors="replace")


def _make_doc_id(filename: str, content: str) -> str:
    return hashlib.sha256(f"{filename}:{content}".encode()).hexdigest()[:12]


async def ingest_file(filepath: Path, doc_type: DocType | None = None) -> IngestResponse:
    start = time.monotonic()
    if doc_type is None:
        doc_type = _detect_doc_type(filepath)
    content = _read_file(filepath, doc_type)
    if not content.strip():
        raise ValueError(f"Empty file: {filepath.name}")
    doc_id = _make_doc_id(filepath.name, content)
    logger.info("Ingesting %s (type=%s)", filepath.name, doc_type.value)
    chunks = chunk_document(content, doc_type, doc_id, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise ValueError(f"No chunks produced from: {filepath.name}")
    for chunk in chunks:
        chunk.metadata["filename"] = filepath.name
    logger.info("Chunked into %d chunks", len(chunks))

    texts = [c.content for c in chunks]
    embeddings = embed_chunks(texts)
    logger.info("Embedded %d chunks", len(embeddings))

    bm25_chunks = [
        {
            "chunk_id": c.id,
            "doc_id": c.doc_id,
            "content": c.content,
            "filename": filepath.name,
            "doc_type": c.doc_type.value,
            "chunk_index": c.chunk_index,
        }
        for c in chunks
    ]
    await bm25_index.index_chunks(bm25_chunks)

    dense_vectors = [
        {
            "id": c.id,
            "vector": emb.tolist(),
            "payload": {
                "content": c.content,
                "doc_id": c.doc_id,
                "filename": filepath.name,
                "doc_type": c.doc_type.value,
                "chunk_index": c.chunk_index,
            },
        }
        for c, emb in zip(chunks, embeddings, strict=False)
    ]
    await asyncio.to_thread(dense_index.upsert_vectors, dense_vectors)

    elapsed = (time.monotonic() - start) * 1000
    logger.info("Indexed %s in %.0fms", filepath.name, elapsed)
    return IngestResponse(
        doc_id=doc_id,
        filename=filepath.name,
        chunk_count=len(chunks),
        message=f"Successfully ingested {filepath.name} ({len(chunks)} chunks)",
    )


async def ingest_directory(dirpath: Path) -> list[IngestResponse]:
    results = []
    for f in sorted(dirpath.rglob("*")):
        if f.is_file() and f.suffix.lower() in EXTENSION_MAP:
            try:
                results.append(await ingest_file(f))
            except Exception as e:
                logger.error("Failed to ingest %s: %s", f, e)
    return results


async def delete_document(doc_id: str):
    await bm25_index.delete_by_doc_id(doc_id)
    await asyncio.to_thread(dense_index.delete_by_doc_id, doc_id)
