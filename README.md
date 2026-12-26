# OpsPilot
Agentic AI incident investigation and resolution platform.

**Status: in progress.** Incident APIs, document search and AI investigation with approval. Dashboard and Docker are next.
See `docs/ARCHITECTURE.md` for the design and plan.

## Run (Python 3.11+)
    cd backend
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload  # http://localhost:8000/docs

## Test
    pytest -v

## Database (PostgreSQL)
Start one locally, then run the migration from `backend/`:

    docker run -d --name opspilot-db -e POSTGRES_USER=opspilot -e POSTGRES_PASSWORD=change-me -e POSTGRES_DB=opspilot -p 5432:5432 postgres:16
    cp ../.env.example .env
    alembic upgrade head

## Dashboard

![OpsPilot dashboard](docs/dashboard.png)
