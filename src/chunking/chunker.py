"""Chunking strategies tuned per document type."""

from src.models import Chunk, DocType


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into chunks of approximate chunk_size tokens (words), with overlap."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        if chunk_words:
            chunks.append(" ".join(chunk_words))
        start = end - overlap
    return chunks


def _chunk_markdown(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Chunk markdown by sections (## headings), falling back to word-level."""
    import re

    sections = re.split(r"(?=^#{1,3}\s)", text, flags=re.MULTILINE)
    sections = [s.strip() for s in sections if s.strip()]

    chunks = []
    for section in sections:
        section_words = len(section.split())
        if section_words <= chunk_size * 1.5:
            chunks.append(section)
        else:
            chunks.extend(_chunk_text(section, chunk_size, overlap))
    return chunks


def _chunk_code(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Chunk code by functions/classes, falling back to line-based splitting."""
    import re

    # Try to split on function/class definitions
    splits = re.split(r"(?=^(?:def |class |function |export ))", text, flags=re.MULTILINE)
    splits = [s.strip() for s in splits if s.strip()]

    if len(splits) > 1:
        chunks = []
        for split in splits:
            if len(split.split()) <= chunk_size * 1.5:
                chunks.append(split)
            else:
                chunks.extend(_chunk_text(split, chunk_size, overlap))
        return chunks

    return _chunk_text(text, chunk_size, overlap)


def _chunk_pdf(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Chunk PDF-extracted text. PDFs often have page breaks or section markers."""
    # Split on form feed (page break) or double newlines
    import re

    pages = re.split(r"\f|\n\n\n+", text)
    pages = [p.strip() for p in pages if p.strip()]

    chunks = []
    for page in pages:
        if len(page.split()) <= chunk_size * 1.5:
            chunks.append(page)
        else:
            chunks.extend(_chunk_text(page, chunk_size, overlap))
    return chunks


def chunk_document(
    content: str,
    doc_type: DocType,
    doc_id: str,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> list[Chunk]:
    """Chunk a document based on its type.

    Returns a list of Chunk objects with sequential indices.
    """
    chunkers = {
        DocType.markdown: _chunk_markdown,
        DocType.code: _chunk_code,
        DocType.pdf: _chunk_pdf,
    }

    chunker = chunkers.get(doc_type, _chunk_text)
    raw_chunks = chunker(content, chunk_size, chunk_overlap)

    return [
        Chunk(
            id=f"{doc_id}_chunk_{i}",
            doc_id=doc_id,
            content=text,
            chunk_index=i,
            doc_type=doc_type,
        )
        for i, text in enumerate(raw_chunks)
    ]
