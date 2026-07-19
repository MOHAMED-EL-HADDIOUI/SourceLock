"""Tests for API endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


def _build_test_app():
    """Build a test app with mocked internals, no lifespan."""
    mock_bm25 = MagicMock()
    mock_bm25.ensure_index = AsyncMock()
    mock_bm25.close = AsyncMock()
    mock_bm25_client = AsyncMock()
    mock_bm25_client.ping = AsyncMock(return_value=True)
    mock_bm25_client.search = AsyncMock(return_value={"aggregations": {"docs": {"buckets": []}}})
    mock_bm25.get_client = AsyncMock(return_value=mock_bm25_client)

    mock_dense = MagicMock()
    mock_dense.ensure_collection = MagicMock()
    mock_dense_client = MagicMock()
    mock_dense_client.get_collections = MagicMock()
    mock_dense.get_client = MagicMock(return_value=mock_dense_client)

    mock_settings = MagicMock()
    mock_settings.auth_enabled = False
    mock_settings.cors_origins = "*"
    mock_settings.rate_limit_search = 10000
    mock_settings.rate_limit_ingest = 10000
    mock_settings.rate_limit_delete = 10000
    mock_settings.max_upload_size_mb = 50
    mock_settings.es_index = "test_index"
    mock_settings.debug = False
    mock_settings.app_name = "SourceLock"

    patches = [
        patch("src.config.settings", mock_settings),
        patch("src.app.bm25_index", mock_bm25),
        patch("src.app.dense_index", mock_dense),
    ]
    for p in patches:
        p.start()

    from src.app import app as real_app

    # Create a NEW FastAPI app without the lifespan to avoid real connections
    test_app = FastAPI(title="Test")
    test_app.router.routes = real_app.router.routes

    def cleanup():
        for p in patches:
            p.stop()

    return test_app, cleanup, mock_settings, mock_bm25, mock_dense


# Apply patches at module level BEFORE any src import that triggers connections
# This ensures the first import of src.app uses mocked backends
import src.search.bm25_index as _bm25_mod  # noqa: E402
import src.search.dense_index as _dense_mod  # noqa: E402

_bm25_saved = {
    k: getattr(_bm25_mod, k)
    for k in [
        "_client",
        "get_client",
        "ensure_index",
        "close",
        "index_chunks",
        "search_bm25",
        "delete_by_doc_id",
    ]
}
_dense_saved = {
    k: getattr(_dense_mod, k)
    for k in [
        "_client",
        "get_client",
        "ensure_collection",
        "upsert_vectors",
        "search_dense",
        "delete_by_doc_id",
    ]
}

_mock_bm25 = MagicMock()
_mock_bm25.ensure_index = AsyncMock()
_mock_bm25.close = AsyncMock()
_mock_bm25_client = AsyncMock()
_mock_bm25_client.ping = AsyncMock(return_value=True)
_mock_bm25_client.search = AsyncMock(return_value={"aggregations": {"docs": {"buckets": []}}})
_mock_bm25.get_client = AsyncMock(return_value=_mock_bm25_client)

_mock_dense = MagicMock()
_mock_dense.ensure_collection = MagicMock()
_mock_dense_client = MagicMock()
_mock_dense_client.get_collections = MagicMock()
_mock_dense.get_client = MagicMock(return_value=_mock_dense_client)

_bm25_mod._client = None
_bm25_mod.get_client = _mock_bm25.get_client
_bm25_mod.ensure_index = _mock_bm25.ensure_index
_bm25_mod.close = _mock_bm25.close
_bm25_mod.index_chunks = AsyncMock()
_bm25_mod.search_bm25 = AsyncMock(return_value=[])
_bm25_mod.delete_by_doc_id = AsyncMock()

_dense_mod._client = None
_dense_mod.get_client = _mock_dense.get_client
_dense_mod.ensure_collection = _mock_dense.ensure_collection
_dense_mod.upsert_vectors = MagicMock()
_dense_mod.search_dense = MagicMock(return_value=[])
_dense_mod.delete_by_doc_id = MagicMock()

_mock_settings = MagicMock()
_mock_settings.auth_enabled = False
_mock_settings.cors_origins = "*"
_mock_settings.rate_limit_search = 10000
_mock_settings.rate_limit_ingest = 10000
_mock_settings.rate_limit_delete = 10000
_mock_settings.max_upload_size_mb = 50
_mock_settings.es_index = "test_index"
_mock_settings.debug = False
_mock_settings.app_name = "SourceLock"
_mock_settings.jwt_secret_key = "test-secret-key"
_mock_settings.jwt_algorithm = "HS256"
_mock_settings.jwt_access_token_expire_minutes = 30
_mock_settings.jwt_refresh_token_expire_days = 7
_mock_settings.api_keys = ""

_p = [
    patch("src.config.settings", _mock_settings),
    patch("src.app.bm25_index", _mock_bm25),
    patch("src.app.dense_index", _mock_dense),
]
for pp in _p:
    pp.start()

from src.app import app as _src_app  # noqa: E402


@pytest.fixture
def client():
    """TestClient with lifespan disabled to avoid real backend connections."""
    test_app = FastAPI()
    test_app.router.routes = _src_app.router.routes
    with TestClient(test_app, raise_server_exceptions=False) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert "status" in r.json()
    assert "services" in r.json()


def test_readiness(client):
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"


def test_liveness(client):
    r = client.get("/live")
    assert r.status_code == 200
    assert r.json()["status"] == "alive"


def test_search_empty(client):
    with patch("src.app.hybrid_search", new_callable=AsyncMock, return_value=[]):
        r = client.post("/search", json={"query": "test", "top_k": 5})
        assert r.status_code == 200
        assert r.json()["answer"] == "No relevant documents found."


def test_search_with_results(client):
    chunks = [
        {
            "chunk_id": "c1",
            "doc_id": "d1",
            "content": "text",
            "filename": "f.md",
            "doc_type": "plain",
            "chunk_index": 0,
            "fused_score": 0.9,
        }
    ]
    with (
        patch("src.app.hybrid_search", new_callable=AsyncMock, return_value=chunks),
        patch("src.app.rerank", return_value=chunks),
        patch("src.app.generate", new_callable=AsyncMock, return_value=("Answer [1]", [])),
    ):
        r = client.post("/search", json={"query": "q", "top_k": 1})
        assert r.status_code == 200
        assert r.json()["answer"] == "Answer [1]"


def test_search_empty_query(client):
    with patch("src.app.hybrid_search", new_callable=AsyncMock, return_value=[]):
        r = client.post("/search", json={"query": "", "top_k": 5})
        assert r.status_code == 200


def test_metrics(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "sourcelock" in r.text


def test_auth_blocks_unauthenticated():
    mock_settings_auth = MagicMock()
    mock_settings_auth.auth_enabled = True
    mock_settings_auth.cors_origins = "*"
    mock_settings_auth.rate_limit_search = 10000
    mock_settings_auth.rate_limit_ingest = 10000
    mock_settings_auth.rate_limit_delete = 10000
    mock_settings_auth.max_upload_size_mb = 50
    mock_settings_auth.es_index = "test_index"
    mock_settings_auth.debug = False
    mock_settings_auth.app_name = "SourceLock"
    mock_settings_auth.jwt_secret_key = "test-secret-key"
    mock_settings_auth.jwt_algorithm = "HS256"
    mock_settings_auth.jwt_access_token_expire_minutes = 30
    mock_settings_auth.jwt_refresh_token_expire_days = 7
    mock_settings_auth.api_keys = ""

    with (
        patch("src.config.settings", mock_settings_auth),
        patch("src.app.settings", mock_settings_auth),
        patch("src.auth.security.settings", mock_settings_auth),
        patch("src.auth.dependencies.settings", mock_settings_auth),
    ):
        test_app = FastAPI()
        test_app.router.routes = _src_app.router.routes
        with TestClient(test_app, raise_server_exceptions=False) as c:
            r = c.post("/search", json={"query": "test"})
            assert r.status_code == 401


def test_auth_accepts_valid_token():
    mock_settings_auth = MagicMock()
    mock_settings_auth.auth_enabled = True
    mock_settings_auth.cors_origins = "*"
    mock_settings_auth.rate_limit_search = 10000
    mock_settings_auth.rate_limit_ingest = 10000
    mock_settings_auth.rate_limit_delete = 10000
    mock_settings_auth.max_upload_size_mb = 50
    mock_settings_auth.es_index = "test_index"
    mock_settings_auth.debug = False
    mock_settings_auth.app_name = "SourceLock"
    mock_settings_auth.jwt_secret_key = "test-secret-key"
    mock_settings_auth.jwt_algorithm = "HS256"
    mock_settings_auth.jwt_access_token_expire_minutes = 30
    mock_settings_auth.jwt_refresh_token_expire_days = 7
    mock_settings_auth.api_keys = ""

    with (
        patch("src.config.settings", mock_settings_auth),
        patch("src.app.settings", mock_settings_auth),
        patch("src.auth.security.settings", mock_settings_auth),
        patch("src.auth.dependencies.settings", mock_settings_auth),
        patch("src.app.hybrid_search", new_callable=AsyncMock, return_value=[]),
    ):
        from src.auth.security import create_access_token

        token = create_access_token({"sub": "user1", "role": "reader"})
        test_app = FastAPI()
        test_app.router.routes = _src_app.router.routes
        with TestClient(test_app, raise_server_exceptions=False) as c:
            r = c.post("/search", json={"query": "q"}, headers={"Authorization": f"Bearer {token}"})
            assert r.status_code == 200
