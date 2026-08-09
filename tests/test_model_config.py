"""Tests for model configuration and reproducibility."""

import pytest


def test_model_identifiers_are_configured():
    """Verify all model identifiers are configurable via environment."""
    # Import fresh settings to avoid test interference
    from src.config import Settings
    settings = Settings()

    # Embedding model
    assert hasattr(settings, 'embedding_model')
    assert isinstance(settings.embedding_model, str)
    assert len(settings.embedding_model) > 0

    # Reranker model
    assert hasattr(settings, 'reranker_model')
    assert isinstance(settings.reranker_model, str)

    # LLM models
    assert hasattr(settings, 'anthropic_model')
    assert hasattr(settings, 'openai_model')


def test_model_versions_are_specific():
    """Document that model versions should be pinned for reproducibility."""
    from src.config import Settings
    settings = Settings()

    # BGE embedding model
    assert "BAAI/bge" in settings.embedding_model
    # Note: Hugging Face models use tags, not commit hashes by default
    # For true reproducibility, use: model@revision_hash

    # Anthropic model includes date stamp
    if "claude" in settings.anthropic_model:
        # Format should be: claude-{variant}-{version}-{date}
        # e.g., claude-sonnet-4-20250514
        assert "-20" in settings.anthropic_model  # Has date stamp


def test_model_config_reproducibility():
    """Document model reproducibility constraints."""
    # FACT: Hugging Face models auto-update unless pinned to commit
    # FACT: Anthropic models with date stamps are stable
    # FACT: OpenAI models like "gpt-4" are moving targets

    # This test documents the limitation
    # True reproducibility requires:
    # - Hugging Face: model@commit_hash
    # - Anthropic: dated model names (already used)
    # - OpenAI: use specific model versions when available
    pass
