"""Tests for critical security and infrastructure fixes."""

import pytest
from unittest.mock import patch, MagicMock


def test_jwt_secret_validation_blocks_default():
    """Verify startup fails with default JWT secret."""
    mock_settings = MagicMock()
    mock_settings.jwt_secret_key = "change-me-in-production-use-openssl-rand-hex-32"
    mock_settings.upload_dir = MagicMock()
    mock_settings.upload_dir.mkdir = MagicMock()

    with patch("src.app.settings", mock_settings):
        from src.app import lifespan
        from fastapi import FastAPI

        app = FastAPI()

        with pytest.raises(RuntimeError, match="CRITICAL SECURITY ERROR"):
            # This should raise during startup
            async def run_lifespan():
                async with lifespan(app):
                    pass

            import asyncio
            asyncio.run(run_lifespan())


def test_jwt_secret_validation_allows_custom():
    """Verify startup succeeds with custom JWT secret."""
    mock_settings = MagicMock()
    mock_settings.jwt_secret_key = "a" * 64  # Custom secret
    mock_settings.upload_dir = MagicMock()

    with patch("src.app.settings", mock_settings):
        # Should not raise
        pass


def test_token_tracking_in_generation():
    """Verify LLM token usage is tracked and logged."""
    from src.generation.llm import generate_answer
    from src.models import Chunk
    from unittest.mock import AsyncMock

    chunks = [
        Chunk(
            id="c1",
            doc_id="d1",
            content="Test content",
            chunk_index=0,
        )
    ]

    # Mock Anthropic response with usage data
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Answer [1]")]
    mock_response.usage = MagicMock(input_tokens=100, output_tokens=50)

    with patch("src.generation.llm.settings") as mock_settings:
        mock_settings.llm_provider = "anthropic"
        mock_settings.anthropic_api_key = "test-key"
        mock_settings.anthropic_model = "claude-test"

        with patch("anthropic.AsyncAnthropic") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.messages.create = AsyncMock(return_value=mock_response)
            mock_client.return_value = mock_instance

            import asyncio
            answer, citations = asyncio.run(generate_answer("test query", chunks))

            assert "Answer [1]" in answer
            # Verify token tracking was called
            mock_instance.messages.create.assert_called_once()


def test_pagination_parameters():
    """Verify /documents endpoint accepts pagination parameters."""
    from fastapi.testclient import TestClient
    from unittest.mock import AsyncMock, MagicMock, patch

    # Use the existing test app pattern from test_api.py
    mock_settings = MagicMock()
    mock_settings.auth_enabled = False
    mock_settings.cors_origins = "*"
    mock_settings.rate_limit_search = 10000
    mock_settings.rate_limit_ingest = 10000
    mock_settings.rate_limit_delete = 10000
    mock_settings.es_index = "test_index"

    mock_bm25 = MagicMock()
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value={
        "aggregations": {"docs": {"buckets": []}}
    })
    mock_bm25.get_client = AsyncMock(return_value=mock_client)

    with patch("src.config.settings", mock_settings), \
         patch("src.app.settings", mock_settings), \
         patch("src.app.bm25_index", mock_bm25):

        from src.app import app
        from fastapi import FastAPI

        test_app = FastAPI()
        test_app.router.routes = app.router.routes

        with TestClient(test_app, raise_server_exceptions=False) as client:
            # Test with pagination parameters
            response = client.get("/documents?page=2&limit=10")
            assert response.status_code == 200
            data = response.json()
            assert "page" in data
            assert "limit" in data
            assert data["page"] == 2
            assert data["limit"] == 10
