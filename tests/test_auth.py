"""Tests for authentication and authorization."""

from unittest.mock import MagicMock, patch

from src.auth.models import Role
from src.auth.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_api_key,
    verify_password,
    verify_token,
)


def test_hash_and_verify_password():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed)
    assert not verify_password("wrong", hashed)


def test_create_and_verify_access_token():
    token = create_access_token({"sub": "alice", "role": "admin"})
    data = verify_token(token)
    assert data is not None
    assert data.sub == "alice"
    assert data.role == Role.ADMIN


def test_create_and_verify_refresh_token():
    token = create_refresh_token({"sub": "bob", "role": "reader"})
    data = verify_token(token)
    assert data is not None
    assert data.sub == "bob"
    assert data.role == Role.READER


def test_verify_invalid_token():
    data = verify_token("invalid.token.here")
    assert data is None


def test_verify_api_key():
    with patch("src.auth.security.settings") as mock_settings:
        mock_settings.api_keys = "sk-test123:editor,sk-admin456:admin"
        result = verify_api_key("sk-test123")
        assert result is not None
        assert result.role == Role.EDITOR

        result = verify_api_key("sk-admin456")
        assert result is not None
        assert result.role == Role.ADMIN

        result = verify_api_key("sk-unknown")
        assert result is None


def test_verify_api_key_empty():
    with patch("src.auth.security.settings") as mock_settings:
        mock_settings.api_keys = ""
        result = verify_api_key("sk-anything")
        assert result is None


def test_auth_valid_token():
    """Verify a valid JWT passes auth dependency check."""
    mock_settings = MagicMock()
    mock_settings.auth_enabled = True
    mock_settings.jwt_secret_key = "test-secret"
    mock_settings.jwt_algorithm = "HS256"
    mock_settings.jwt_access_token_expire_minutes = 30

    with (
        patch("src.config.settings", mock_settings),
        patch("src.auth.security.settings", mock_settings),
        patch("src.auth.dependencies.settings", mock_settings),
    ):
        from src.auth.dependencies import get_current_user
        from src.auth.security import create_access_token

        token = create_access_token({"sub": "testuser", "role": "reader"})

        from fastapi import Depends, FastAPI
        from fastapi.testclient import TestClient

        test_app = FastAPI()

        @test_app.get("/test")
        async def test_endpoint(user=Depends(get_current_user)):
            return {"user": user.sub, "role": user.role.value}

        client = TestClient(test_app)
        response = client.get("/test", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        assert response.json()["user"] == "testuser"
        assert response.json()["role"] == "reader"
