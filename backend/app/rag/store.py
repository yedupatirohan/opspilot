"""Embeddings and Qdrant search."""
from collections.abc import Callable
from functools import lru_cache
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from app.core.config import get_settings
from app.rag.ingest import Chunk

Embedder = Callable[[list[str]], list[list[float]]]


class VectorStore:
    def __init__(self, client: QdrantClient, embed: Embedder, collection: str = "knowledge"):
        self.client, self.embed, self.collection = client, embed, collection

    def add(self, document_id: int, filename: str, chunks: list[Chunk]) -> None:
        vectors = self.embed([c.text for c in chunks])
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE),
            )
        points = [
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, f"{document_id}:{c.index}")),
                vector=v,
                payload={"document_id": document_id, "filename": filename, "page": c.page, "text": c.text},
            )
            for c, v in zip(chunks, vectors)
        ]
        self.client.upsert(self.collection, points)

    def search(self, query: str, limit: int = 4) -> list[dict]:
        if not self.client.collection_exists(self.collection):
            return []
        result = self.client.query_points(self.collection, query=self.embed([query])[0], limit=limit)
        return [{**p.payload, "score": round(p.score, 4)} for p in result.points]


@lru_cache
def get_store() -> VectorStore:
    from sentence_transformers import SentenceTransformer  # heavy, so loaded on first use

    settings = get_settings()
    model = SentenceTransformer(settings.embedding_model)
    url = settings.qdrant_url
    # "path:./folder" runs Qdrant inside this process, so Docker isn't needed for development.
    client = QdrantClient(path=url[5:]) if url.startswith("path:") else QdrantClient(url=url)
    return VectorStore(client, lambda texts: model.encode(texts, normalize_embeddings=True).tolist())
