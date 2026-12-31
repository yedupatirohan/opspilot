# Architecture

```mermaid
flowchart LR
  UI[React dashboard] --> API[FastAPI]
  API --> DB[(SQL database)]
  API --> QD[(Qdrant)]
  API --> G[LangGraph workflow]
  G --> QD
  G --> OL[Ollama, Llama 3.2]
```

```mermaid
flowchart TD
  C[Classify] --> R[Retrieve]
  R -->|nothing relevant| I[Insufficient evidence]
  R --> A[Analyse] --> S[Recommend] --> V[Verify]
  V -->|claim not in sources| R
  V -->|retries used up| I
  V -->|sources matched| REP[Report]
  REP -->|risky step| H[Human approval]
```

## Request flow
1. Uploaded runbooks are split into chunks, embedded and stored in Qdrant.
2. An incident is created and saved in the database.
3. Investigate runs the workflow and saves the report and agent log.
4. Code matches each cause and step to the source text. Model objections are shown as warnings.
5. A person approves or rejects risky steps. The decision is stored; nothing is executed.

## Not built
Login on non-approval endpoints, and PostgreSQL and Docker verification.