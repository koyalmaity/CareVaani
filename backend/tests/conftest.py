"""Pytest fixtures configuring an isolated test database and FastAPI TestClient."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Configure environment before importing app modules
TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["CV_STT_PROVIDER"] = "mock"
os.environ["CV_TTS_PROVIDER"] = "mock"

import sys

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import Base, get_db  # noqa: E402
import app.models  # noqa: E402, F401
from app.main import app  # noqa: E402


if TEST_DB_URL.startswith("sqlite"):
    test_engine = create_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
else:
    test_engine = create_engine(TEST_DB_URL, pool_pre_ping=True, future=True)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    # Also ensure scheduler/database module engine check works against test_engine
    import app.database as db_module

    original_engine = db_module.engine
    original_session = db_module.SessionLocal
    db_module.engine = test_engine
    db_module.SessionLocal = TestingSessionLocal

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    db_module.engine = original_engine
    db_module.SessionLocal = original_session


def register_user(client: TestClient, email: str, name: str, role: str = "elder") -> dict:
    res = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": name,
            "password": "StrongPassword123!",
            "role": role,
            "preferred_language": "en-IN",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()

