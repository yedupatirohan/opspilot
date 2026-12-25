"""Turn an uploaded file into page-aware text chunks."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

ALLOWED = {".pdf", ".txt", ".md"}


@dataclass
class Chunk:
    text: str
    page: int | None  # only PDFs have pages
    index: int


def extract_pages(filename: str, data: bytes) -> list[tuple[int | None, str]]:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED:
        raise ValueError(f"Unsupported file type: {suffix or 'none'}")
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        return [(n, page.extract_text() or "") for n, page in enumerate(reader.pages, 1)]
    return [(None, data.decode("utf-8"))]


def chunk_document(filename: str, data: bytes) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks: list[Chunk] = []
    for page, text in extract_pages(filename, data):
        for piece in splitter.split_text(text):
            chunks.append(Chunk(piece, page, len(chunks)))
    return chunks
