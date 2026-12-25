import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.db.session import get_db
from app.main import create_app

VALID = {"title": "API 500 errors", "description": "HTTP 500 after database connection failures"}


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)

    def override():
        with Session(engine, expire_on_commit=False) as db:
            yield db

    app = create_app()
    app.dependency_overrides[get_db] = override
    return TestClient(app)


def test_create_then_read(client) -> None:
    created = client.post("/api/incidents", json=VALID)
    assert created.status_code == 201
    assert client.get(f"/api/incidents/{created.json()['id']}").json()["status"] == "open"
    assert len(client.get("/api/incidents").json()) == 1


def test_validation_and_missing(client) -> None:
    assert client.post("/api/incidents", json={"title": "x", "description": "y"}).status_code == 422
    assert client.get("/api/incidents?severity=urgent").status_code == 422
    assert client.get("/api/incidents/999").status_code == 404
