import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.db.session import get_db
from app.main import create_app
from app.rag.ingest import chunk_document
from app.rag.store import VectorStore, get_store

WORDS = ["database", "connection", "disk", "memory"]


def fake_embed(texts: list[str]) -> list[list[float]]:
    """Word counts stand in for the real model, so tests need no download."""
    return [[float(t.lower().count(w)) for w in WORDS] + [0.1] for t in texts]


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)

    def db():
        with Session(engine, expire_on_commit=False) as session:
            yield session

    store = VectorStore(QdrantClient(":memory:"), fake_embed)
    app = create_app()
    app.dependency_overrides[get_db] = db
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app)


def upload(client, name: str, data: bytes):
    return client.post("/api/documents/upload", files={"file": (name, data)})


def test_upload_and_search_returns_source(client) -> None:
    assert upload(client, "db.md", b"database connection pool exhausted").status_code == 201
    assert upload(client, "disk.txt", b"disk is full").status_code == 201
    top = client.get("/api/documents/search?q=database connection error").json()[0]
    assert top["filename"] == "db.md" and top["page"] is None
    assert client.get("/api/documents").json()[0]["status"] == "indexed"


def test_rejects_bad_files(client) -> None:
    assert upload(client, "run.exe", b"x").status_code == 415
    assert upload(client, "empty.txt", b"   ").status_code == 422


def test_long_text_is_split() -> None:
    chunks = chunk_document("a.txt", ("restart the service. " * 200).encode())
    assert len(chunks) > 1 and all(len(c.text) <= 800 for c in chunks)
