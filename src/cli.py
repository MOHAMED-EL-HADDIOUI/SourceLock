#!/usr/bin/env python3
"""SourceLock CLI."""

import argparse
import asyncio
import json
import sys
from pathlib import Path


def cmd_ingest(args):
    from src.pipeline import ingest_directory, ingest_file
    from src.search import bm25_index, dense_index

    async def _run():
        await bm25_index.ensure_index()
        await asyncio.to_thread(dense_index.ensure_collection)
        target = Path(args.path)
        if target.is_file():
            result = await ingest_file(target)
            print(json.dumps(result.model_dump(), indent=2))
        elif target.is_dir():
            results = await ingest_directory(target)
            for r in results:
                print(json.dumps(r.model_dump(), indent=2))
        else:
            print(f"Error: {target} not found", file=sys.stderr)
            sys.exit(1)

    asyncio.run(_run())


def cmd_search(args):
    from src.config import settings
    from src.generation import generate
    from src.models import Chunk
    from src.search import bm25_index, dense_index
    from src.search.hybrid import hybrid_search
    from src.search.reranker import rerank

    async def _run():
        await bm25_index.ensure_index()
        await asyncio.to_thread(dense_index.ensure_collection)
        fused = await hybrid_search(args.query, top_k=settings.reranker_top_k)
        if not fused:
            print("No results found.")
            return
        reranked = rerank(args.query, fused, top_k=args.top_k)
        if args.no_generate:
            for i, c in enumerate(reranked, 1):
                print(f"\n--- Result {i} (score: {c['reranked_score']:.3f}) ---")
                print(f"Source: {c.get('filename', '?')} [chunk {c.get('chunk_index', 0)}]")
                print(c["content"][:300])
            return
        chunk_objects = [
            Chunk(
                id=c["chunk_id"],
                doc_id=c["doc_id"],
                content=c["content"],
                metadata={
                    "filename": c.get("filename", ""),
                    "doc_type": c.get("doc_type", "plain"),
                    "chunk_index": c.get("chunk_index", 0),
                },
                reranked_score=c.get("reranked_score"),
            )
            for c in reranked
        ]
        answer, citations = await generate(args.query, chunk_objects)
        print("\n=== Answer ===\n")
        print(answer)
        print("\n=== Citations ===\n")
        for cite in citations:
            print(f"  [{cite.chunk_id}] {cite.filename}")
            print(f"    {cite.chunk_content[:150]}...")

    asyncio.run(_run())


def main():
    parser = argparse.ArgumentParser(description="SourceLock CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    p_ingest = sub.add_parser("ingest")
    p_ingest.add_argument("path")
    p_ingest.set_defaults(func=cmd_ingest)
    p_search = sub.add_parser("search")
    p_search.add_argument("query")
    p_search.add_argument("--top-k", type=int, default=5)
    p_search.add_argument("--no-generate", action="store_true")
    p_search.set_defaults(func=cmd_search)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
