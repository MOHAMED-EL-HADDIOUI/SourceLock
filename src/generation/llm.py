"""LLM generation with per-sentence citations."""

from __future__ import annotations

import logging
import re
import time

from src.config import settings
from src.models import Chunk, Citation

logger = logging.getLogger(__name__)


def _build_citation_context(chunks: list[Chunk]) -> str:
    """Build numbered context blocks for the LLM prompt."""
    parts = []
    for i, chunk in enumerate(chunks):
        parts.append(
            f"[{i + 1}] Document: {chunk.metadata.get('filename', 'unknown')} "
            f"(chunk {chunk.chunk_index}):\n{chunk.content}"
        )
    return "\n\n".join(parts)


SYSTEM_PROMPT = (
    "You are SourceLock, a retrieval-augmented assistant. "
    "You answer questions using ONLY the provided source chunks. "
    "Every factual claim MUST cite its source using the [N] notation "
    "from the context blocks. If the context doesn't contain enough "
    "information to answer, say so explicitly. "
    "Do not hallucinate or add information not present in the sources."
)


def _build_user_prompt(query: str, chunks: list[Chunk]) -> str:
    context = _build_citation_context(chunks)
    return (
        f"Answer the following question using ONLY the provided sources. "
        f"Cite every claim with [N] references.\n\n"
        f"Sources:\n{context}\n\n"
        f"Question: {query}\n\n"
        f"Provide a comprehensive answer with citations for each claim. "
        f"Format citations as [1], [2], etc."
    )


def _extract_citations(answer: str, chunks: list[Chunk]) -> list[Citation]:
    """Extract citation references from the answer and map to source chunks."""
    citation_pattern = re.compile(r"\[(\d+)\]")
    matches = citation_pattern.findall(answer)

    citations = []
    seen = set()
    for match in matches:
        idx = int(match) - 1
        if 0 <= idx < len(chunks) and idx not in seen:
            seen.add(idx)
            chunk = chunks[idx]
            citations.append(
                Citation(
                    claim=f"Referenced as [{match}]",
                    chunk_id=chunk.id,
                    doc_id=chunk.doc_id,
                    filename=chunk.metadata.get("filename", "unknown"),
                    chunk_content=chunk.content[:200],
                    score=chunk.reranked_score or 0.0,
                )
            )
    sentences = re.split(r"(?<=[.!?])\s+", answer)
    for sent in sentences:
        for match in re.findall(citation_pattern, sent):
            for cite in citations:
                if cite.claim == f"Referenced as [{match}]":
                    cite.claim = sent.strip()
                    break
    return citations


async def generate_answer(query: str, chunks: list[Chunk]) -> tuple[str, list[Citation]]:
    """Generate an answer with citations using the configured LLM."""
    start = time.monotonic()
    user_prompt = _build_user_prompt(query, chunks)

    answer = ""
    input_tokens = 0
    output_tokens = 0
    model_used = ""

    if settings.llm_provider == "anthropic":
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        response = await client.messages.create(
            model=settings.anthropic_model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
        answer = response.content[0].text
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        model_used = settings.anthropic_model
    elif settings.llm_provider == "openai":
        import openai

        client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        response = await client.chat.completions.create(
            model=settings.openai_model,
            max_tokens=2048,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        answer = response.choices[0].message.content or ""
        if response.usage:
            input_tokens = response.usage.prompt_tokens
            output_tokens = response.usage.completion_tokens
        model_used = settings.openai_model
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")

    citations = _extract_citations(answer, chunks)
    elapsed = (time.monotonic() - start) * 1000

    total_tokens = input_tokens + output_tokens
    logger.info(
        "Generated answer with %d citations (%.0fms) | model=%s tokens=%d (in=%d out=%d)",
        len(citations), elapsed, model_used, total_tokens, input_tokens, output_tokens
    )

    return answer, citations
