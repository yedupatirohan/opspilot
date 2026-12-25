import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import KnowledgeDocument
from app.db.session import get_db
from app.rag.ingest import ALLOWED, chunk_document
from app.rag.store import VectorStore, get_store

router = APIRouter(prefix="/api/documents", tags=["documents"])
log = logging.getLogger(__name__)
MAX_BYTES = 10 * 1024 * 1024


@router.post("/upload", status_code=201)
def upload(file: UploadFile, db: Session = Depends(get_db), store: VectorStore = Depends(get_store)) -> dict:
    name = Path(file.filename or "").name
    if Path(name).suffix.lower() not in ALLOWED:
        raise HTTPException(415, "Upload a PDF, TXT or Markdown file")
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 10 MB")
    try:
        chunks = chunk_document(name, data)
    except Exception:
        log.exception("could not read %s", name)
        raise HTTPException(422, "Could not read this file") from None
    if not chunks:
        raise HTTPException(422, "No text found (scanned PDFs need OCR)")

    document = KnowledgeDocument(filename=name, status="pending")
    db.add(document)
    db.commit()
    try:
        store.add(document.id, name, chunks)
    except Exception:
        log.exception("indexing failed for document %s", document.id)
        document.status = "failed"
        db.commit()
        raise HTTPException(503, "Indexing failed; check the vector database") from None
    document.status = "indexed"
    db.commit()
    return {"id": document.id, "filename": name, "status": document.status, "chunks": len(chunks)}


@router.get("")
def list_documents(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(KnowledgeDocument).order_by(KnowledgeDocument.id.desc()))
    return [{"id": d.id, "filename": d.filename, "status": d.status} for d in rows]


@router.get("/search")
def search(
    q: str = Query(min_length=3, max_length=500),
    limit: int = Query(4, ge=1, le=10),
    store: VectorStore = Depends(get_store),
) -> list[dict]:
    return store.search(q, limit)
