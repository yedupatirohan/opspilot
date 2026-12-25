# Architecture (planned design)

```mermaid
flowchart LR
  UI[React dashboard] --> API[FastAPI]
  API --> PG[(PostgreSQL)]
  API --> ING[Ingestion] --> QD[(Qdrant)]
  API --> G[LangGraph workflow]
  G --> QD
  G --> OL[Ollama, private network]
  G --> PG
```

## Agent workflow
```mermaid
flowchart TD
  C[Classify] --> R[Retrieve]
  R -->|no relevant context| I[Insufficient evidence report]
  R --> A[Root cause analysis] --> S[Recommend] --> V[Verify]
  V -->|unsupported, retries left| R
  V -->|still unsupported| I
  V -->|supported| REP[Report]
  REP -->|has operational action| H{Human approval}
  REP -->|advice only| E[End]
  H -->|approve or reject, recorded| E
```

## Request lifecycle
1. `POST /api/incidents` validates and stores the incident.
2. `POST /api/incidents/{id}/investigate` creates a session and starts the graph.
3. Each agent reads and writes typed state, and logs its execution.
4. Retrieval returns chunks with document name, page and score.
5. Verification checks that cited chunk IDs exist (in code), then that they support the claim (LLM).
6. The graph pauses for approval using a PostgreSQL checkpoint, so it survives restarts.
7. `GET /api/incidents/{id}/report` returns causes, steps, citations and confidence.

## Design decisions
- OpsPilot never executes commands. Approval only records a human decision.
- Confidence comes from retrieval scores and the share of verified claims, not the model's self-rating.
- Retrieved documents are treated as untrusted data, never as instructions.
- LLM access sits behind one interface, so tests use a fake model.
- Approval endpoints require an authenticated user.

## Plan
| Phase | Deliverable | Done when |
|---|---|---|
| 1 | Architecture, skeleton | Health tests pass |
| 2 | API, models, Alembic, auth | CRUD tests pass |
| 3 | Ingestion, embeddings, Qdrant | Retrieval tests pass |
| 4 | LangGraph agents (fake LLM) | Branch and retry tests pass |
| 5 | Ollama integration | Real model returns valid JSON |
| 6 | Investigation, verification, approval | End-to-end test passes |
| 7 | React dashboard | Full flow works in browser |
| 8 | Docker Compose | Clean start is healthy |
| 9 | Integration tests | Suite passes |
| 10 | Docs and review | Fresh clone follows README |
