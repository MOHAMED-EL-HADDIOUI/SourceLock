"""Tests for the ingestion pipeline."""

from pathlib import Path

from src.models import DocType
from src.pipeline import _detect_doc_type, _make_doc_id, _read_file


def test_detect_doc_type_markdown():
    assert _detect_doc_type(Path("readme.md")) == DocType.markdown
    assert _detect_doc_type(Path("docs.markdown")) == DocType.markdown


def test_detect_doc_type_code():
    assert _detect_doc_type(Path("main.py")) == DocType.code
    assert _detect_doc_type(Path("app.js")) == DocType.code
    assert _detect_doc_type(Path("config.yaml")) == DocType.code


def test_detect_doc_type_pdf():
    assert _detect_doc_type(Path("paper.pdf")) == DocType.pdf


def test_detect_doc_type_plain():
    assert _detect_doc_type(Path("notes.txt")) == DocType.plain
    assert _detect_doc_type(Path("unknown")) == DocType.plain


def test_make_doc_id_deterministic():
    id1 = _make_doc_id("test.md", "hello world")
    id2 = _make_doc_id("test.md", "hello world")
    assert id1 == id2
    assert len(id1) == 12


def test_make_doc_id_unique_per_content():
    id1 = _make_doc_id("test.md", "hello world")
    id2 = _make_doc_id("test.md", "different content")
    assert id1 != id2


def test_read_file_text(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("hello world")
    assert _read_file(f, DocType.plain) == "hello world"


def test_read_file_encoding(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("café résumé", encoding="utf-8")
    assert _read_file(f, DocType.plain) == "café résumé"
