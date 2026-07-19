"""RAG evaluation framework — retrieval and generation metrics."""

from src.evaluation.generation import (
    citation_accuracy,
    faithfulness_score,
)
from src.evaluation.retrieval import (
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)

__all__ = [
    "recall_at_k",
    "precision_at_k",
    "mrr",
    "ndcg_at_k",
    "citation_accuracy",
    "faithfulness_score",
]
