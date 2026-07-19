"""Tests for reciprocal rank fusion."""

from src.search.hybrid import reciprocal_rank_fusion


def test_basic_rrf():
    list_a = [
        {"chunk_id": "a", "content": "alpha"},
        {"chunk_id": "b", "content": "beta"},
        {"chunk_id": "c", "content": "gamma"},
    ]
    list_b = [
        {"chunk_id": "b", "content": "beta"},
        {"chunk_id": "c", "content": "gamma"},
        {"chunk_id": "d", "content": "delta"},
    ]
    result = reciprocal_rank_fusion([list_a, list_b])
    assert result[0]["chunk_id"] == "b"
    assert len(result) == 4


def test_rrf_single_list():
    items = [{"chunk_id": "x", "content": "x"}, {"chunk_id": "y", "content": "y"}]
    result = reciprocal_rank_fusion([items])
    assert [r["chunk_id"] for r in result] == ["x", "y"]


def test_rrf_empty():
    result = reciprocal_rank_fusion([[], []])
    assert result == []


def test_rrf_preserves_metadata():
    list_a = [{"chunk_id": "a", "content": "hello", "doc_id": "d1"}]
    result = reciprocal_rank_fusion([list_a])
    assert result[0]["doc_id"] == "d1"
    assert result[0]["fused_score"] > 0
