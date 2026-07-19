"""Tests for the generation module."""

from src.generation.llm import _build_citation_context, _extract_citations
from src.models import Chunk, DocType


def _make_chunk(chunk_id: str = "c1", filename: str = "test.md") -> Chunk:
    return Chunk(
        id=chunk_id,
        doc_id="d1",
        content=f"Content of {chunk_id}",
        doc_type=DocType.plain,
        metadata={"filename": filename},
        chunk_index=0,
    )


def test_build_citation_context():
    chunks = [_make_chunk("c1"), _make_chunk("c2")]
    context = _build_citation_context(chunks)
    assert "[1]" in context
    assert "[2]" in context
    assert "c1" in context
    assert "c2" in context


def test_extract_citations_basic():
    chunks = [_make_chunk("c1"), _make_chunk("c2")]
    answer = "The answer is here [1] and also [2]."
    citations = _extract_citations(answer, chunks)
    assert len(citations) == 2
    assert citations[0].chunk_id == "c1"
    assert citations[1].chunk_id == "c2"


def test_extract_citations_deduplicates():
    chunks = [_make_chunk("c1")]
    answer = "First [1] and again [1]."
    citations = _extract_citations(answer, chunks)
    assert len(citations) == 1


def test_extract_citations_out_of_range():
    chunks = [_make_chunk("c1")]
    answer = "Reference [99] which doesn't exist."
    citations = _extract_citations(answer, chunks)
    assert len(citations) == 0


def test_extract_citations_empty():
    chunks = [_make_chunk("c1")]
    answer = "No citations here."
    citations = _extract_citations(answer, chunks)
    assert len(citations) == 0


def test_extract_citations_with_claim():
    chunks = [_make_chunk("c1")]
    answer = "The API uses OAuth2 [1] for authentication."
    citations = _extract_citations(answer, chunks)
    assert len(citations) == 1
    assert "OAuth2" in citations[0].claim
