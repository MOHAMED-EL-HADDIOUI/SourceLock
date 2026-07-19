"""Tests for database layer."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.auth.security import hash_password, verify_password
from src.db.models import Base, User


@pytest.fixture
def db_session():
    """Create an in-memory SQLite test database."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    session = TestSession()
    yield session
    session.close()


def test_create_user(db_session):
    user = User(
        username="alice",
        email="alice@test.com",
        password_hash=hash_password("secret123"),
        role="admin",
    )
    db_session.add(user)
    db_session.commit()
    assert user.id is not None
    assert user.username == "alice"
    assert user.role == "admin"


def test_unique_username(db_session):
    u1 = User(username="bob", email="bob@test.com", password_hash="x", role="reader")
    u2 = User(username="bob", email="bob2@test.com", password_hash="y", role="reader")
    db_session.add(u1)
    db_session.commit()
    db_session.add(u2)
    with pytest.raises(Exception):
        db_session.commit()


def test_unique_email(db_session):
    u1 = User(username="carol", email="carol@test.com", password_hash="x", role="reader")
    u2 = User(username="carol2", email="carol@test.com", password_hash="y", role="reader")
    db_session.add(u1)
    db_session.commit()
    db_session.add(u2)
    with pytest.raises(Exception):
        db_session.commit()


def test_password_verification(db_session):
    hashed = hash_password("mypassword")
    user = User(username="dave", email="dave@test.com", password_hash=hashed, role="editor")
    db_session.add(user)
    db_session.commit()
    assert verify_password("mypassword", user.password_hash)
    assert not verify_password("wrongpassword", user.password_hash)


def test_user_disabled_flag(db_session):
    user = User(
        username="eve", email="eve@test.com", password_hash="x", role="reader", disabled=True
    )
    db_session.add(user)
    db_session.commit()
    assert user.disabled is True
    user.disabled = False
    db_session.commit()
    assert user.disabled is False


def test_role_enum(db_session):
    for role in ["admin", "editor", "reader"]:
        user = User(username=f"user_{role}", email=f"{role}@test.com", password_hash="x", role=role)
        db_session.add(user)
    db_session.commit()
    users = db_session.query(User).all()
    assert len(users) == 3
