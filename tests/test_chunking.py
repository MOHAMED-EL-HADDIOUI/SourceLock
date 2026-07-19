"""Tests for the chunking module."""

from src.chunking.chunker import chunk_document
from src.models import DocType


def test_chunk_plain_text():
    text = " ".join(["word"] * 1000)
    chunks = chunk_document(text, DocType.plain, "doc1", chunk_size=100, chunk_overlap=20)
    assert len(chunks) > 1
    assert all(c.doc_id == "doc1" for c in chunks)
    assert all(c.chunk_index == i for i, c in enumerate(chunks))


def test_chunk_markdown_sections():
    text = """# Introduction

This is the intro section with some content about the project.

## Architecture

The architecture uses a modular design with clear separation of concerns.

## API

The API follows REST conventions with JSON payloads.
"""
    chunks = chunk_document(text, DocType.markdown, "doc1", chunk_size=50, chunk_overlap=10)
    assert len(chunks) >= 3
    assert any("Introduction" in c.content for c in chunks)
    assert any("Architecture" in c.content for c in chunks)
    assert any("API" in c.content for c in chunks)


def test_chunk_code_functions():
    text = """import os

def hello():
    print("hello")

def world():
    print("world")

class MyClass:
    def method(self):
        pass
"""
    chunks = chunk_document(text, DocType.code, "doc1", chunk_size=20, chunk_overlap=5)
    assert len(chunks) >= 2


def test_chunk_ids_are_unique():
    text = " ".join(["sentence"] * 200)
    chunks = chunk_document(text, DocType.plain, "doc1", chunk_size=50, chunk_overlap=10)
    ids = [c.id for c in chunks]
    assert len(ids) == len(set(ids))
