import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import Base, User
from app.db.session import get_db
from app.llm.ollama import get_llm
from app.main import create_app
from app.rag.store import get_store


class Store:
    def search(self, query, limit):
        return [{"filename": "db.md", "page": None, "score": 0.5, "text": "pool exhausted, check or restart"}]


def fake(agent, prompt):
    return json.dumps({
        "classify": {"category": "database", "severity": "high", "services": ["api"]},
        "analyze": {"causes": [{"cause": "pool", "reasoning": "runbook", "sources": [1]}]},
        "recommend": {"steps": [{"action": "restart", "expected": "up", "risky": True, "sources": [1]}]},
        "verify": {"unsupported": []},
    }[agent])


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(get_settings(), "secret_key", "k" * 32)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(User(email="a@b.co", password_hash=hash_password("password123")))
        s.commit()

    def db():
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app = create_app()
    app.dependency_overrides.update({get_db: db, get_llm: lambda: fake, get_store: Store})
    return TestClient(app)


def test_investigate_then_approve(client) -> None:
    client.post("/api/incidents", json={"title": "API 500", "description": "database connection failures"})
    result = client.post("/api/incidents/1/investigate").json()
    assert result["status"] == "awaiting_approval"
    url = f"/api/approvals/{result['approval_id']}/approve"
    assert client.post(url).status_code == 401
    bad = client.post("/api/auth/login", json={"email": "a@b.co", "password": "nope"})
    assert bad.status_code == 401
    login = client.post("/api/auth/login", json={"email": "a@b.co", "password": "password123"})
    auth = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert client.post(url, headers=auth).json()["status"] == "approved"
    assert client.post(url, headers=auth).status_code == 409
    assert client.get("/api/incidents/1/report").json()["status"] == "approved"


def test_missing_incident(client) -> None:
    assert client.post("/api/incidents/9/investigate").status_code == 404
