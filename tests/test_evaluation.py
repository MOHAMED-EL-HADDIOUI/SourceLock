"""Tests for the RAG evaluation framework."""

from src.evaluation.generation import (
    citation_accuracy,
    faithfulness_score,
    hallucination_rate,
)
from src.evaluation.retrieval import (
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


def test_recall_at_k_perfect():
    assert recall_at_k(["a", "b", "c"], {"a", "b", "c"}, 3) == 1.0


def test_recall_at_k_partial():
    assert recall_at_k(["a", "x", "b"], {"a", "b", "c"}, 3) == 2 / 3


def test_recall_at_k_empty():
    assert recall_at_k([], {"a"}, 5) == 0.0


def test_precision_at_k_perfect():
    assert precision_at_k(["a", "b"], {"a", "b"}, 2) == 1.0


def test_precision_at_k_mixed():
    assert precision_at_k(["a", "x", "b"], {"a", "b"}, 3) == 2 / 3


def test_mrr_first():
    assert mrr(["a", "b", "c"], {"a"}) == 1.0


def test_mrr_second():
    assert mrr(["x", "a", "c"], {"a"}) == 0.5


def test_mrr_not_found():
    assert mrr(["x", "y", "z"], {"a"}) == 0.0


def test_ndcg_perfect():
    result = ndcg_at_k(["a", "b"], {"a", "b"}, 2)
    assert result == 1.0


def test_ndcg_partial():
    # Non-relevant doc first, relevant second → NDCG < 1.0
    result = ndcg_at_k(["x", "a"], {"a", "b"}, 2)
    assert 0.0 < result < 1.0


def test_citation_accuracy_all_valid():
    chunks = [{"id": "c1"}, {"id": "c2"}]
    acc, invalid = citation_accuracy("Answer [1] and [2]", chunks)
    assert acc == 1.0
    assert invalid == []


def test_citation_accuracy_some_invalid():
    chunks = [{"id": "c1"}]
    acc, invalid = citation_accuracy("Answer [1] and [99]", chunks)
    assert acc == 0.5
    assert "[99]" in invalid


def test_faithfulness_all_cited():
    answer = "First claim [1]. Second claim [2]."
    assert faithfulness_score(answer, []) == 1.0


def test_faithfulness_none_cited():
    answer = "First claim. Second claim."
    assert faithfulness_score(answer, []) == 0.0


def test_hallucination_rate_inverse():
    answer = "Cited [1]. Not cited."
    rate = hallucination_rate(answer, [])
    assert rate == 0.5
