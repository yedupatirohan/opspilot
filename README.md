# OpsPilot
Agentic AI incident investigation with runbook retrieval, a local LLM and human approval.

![OpsPilot dashboard](docs/dashboard.png)

## Features
- Upload PDF, TXT and Markdown runbooks and search them with Sentence Transformers and Qdrant.
- A LangGraph workflow classifies, retrieves, analyses, recommends and verifies.
- Runs Llama 3.2 locally through Ollama.
- Citations are matched to source wording in code.
- Risky steps wait for human approval. OpsPilot never executes commands.
- React dashboard, analytics API and similar-incident search.

## Run locally (Windows)
Needs Python 3.11+, Node.js and Ollama.

    ollama pull llama3.2:3b
    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

Create `backend/.env`:

    DATABASE_URL=sqlite:///./opspilot.db
    QDRANT_URL=path:./qdrant_data
    SECRET_KEY=a-random-string-of-32-or-more-characters

Start the backend:

    alembic upgrade head
    python -m app.create_user
    uvicorn app.main:app

In a second terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173 and upload the files in `knowledge_base/`.
API docs are at http://localhost:8000/docs.

## Tests
From `backend/`, run `pytest`. Tests use a fake model.

## Limitations
- Login protects approvals only; other endpoints are open. For local use only.
- Citation matching compares words, not meaning.
- A 3B model can give incomplete answers, so check reports by hand.
- Tested with SQLite; PostgreSQL and Docker are not yet verified.