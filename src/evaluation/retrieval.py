"""Retrieval evaluation metrics — Recall@K, Precision@K, MRR, NDCG."""

import math


def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Fraction of relevant documents found in top-K results."""
    if not relevant:
        return 0.0
    retrieved_k = set(retrieved[:k])
    return len(retrieved_k & relevant) / len(relevant)


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Fraction of top-K results that are relevant."""
    if k == 0:
        return 0.0
    retrieved_k = set(retrieved[:k])
    return len(retrieved_k & relevant) / k


def mrr(retrieved: list[str], relevant: set[str]) -> float:
    """Mean Reciprocal Rank — 1/rank of first relevant result."""
    for i, doc_id in enumerate(retrieved):
        if doc_id in relevant:
            return 1.0 / (i + 1)
    return 0.0


def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Normalized Discounted Cumulative Gain at K."""
    if not relevant or k == 0:
        return 0.0

    def dcg(scores: list[float]) -> float:
        return sum(s / math.log2(i + 2) for i, s in enumerate(scores))

    # Actual DCG
    ideal_scores = [1.0 if doc_id in relevant else 0.0 for doc_id in retrieved[:k]]
    actual_dcg = dcg(ideal_scores)

    # Ideal DCG
    ideal_list = sorted(ideal_scores, reverse=True)
    ideal_dcg = dcg(ideal_list)

    if ideal_dcg == 0:
        return 0.0
    return actual_dcg / ideal_dcg
