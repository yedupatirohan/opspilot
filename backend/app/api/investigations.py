import secrets
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.graph import build_graph
from app.core.config import get_settings
from app.db.models import AgentExecutionLog, Approval, Incident, InvestigationSession
from app.db.session import get_db
from app.llm.ollama import get_llm
from app.rag.store import get_store

router = APIRouter(prefix="/api", tags=["investigations"])


@router.post("/incidents/{incident_id}/investigate")
def investigate(incident_id: int, db: Session = Depends(get_db),
                llm=Depends(get_llm), store=Depends(get_store)) -> dict:
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(404, "Incident not found")
    graph = build_graph(llm, store.search, get_settings().max_verification_retries)
    config = {"configurable": {"thread_id": str(uuid4())}}
    visited: list[str] = []
    try:
        text = f"{incident.title}. {incident.description}"
        for update in graph.stream({"incident": text}, config, stream_mode="updates"):
            visited += [name for name in update if not name.startswith("__")]
    except httpx.HTTPError as error:
        raise HTTPException(503, f"Model call failed. Is Ollama running? {error}") from None
    except ValidationError:
        raise HTTPException(502, "The model returned invalid output. Try again.") from None

    state = graph.get_state(config).values
    report = state["report"]
    risky = any(step["risky"] for step in report.get("steps", []))
    status = "awaiting_approval" if risky else report["status"]
    session = InvestigationSession(incident_id=incident.id, status=status, report=report,
                                   confidence=report.get("retrieval_confidence"))
    db.add(session)
    db.flush()
    db.add_all(AgentExecutionLog(session_id=session.id, agent=a, status="completed") for a in visited)
    approval_id = None
    if risky:
        approval = Approval(session_id=session.id)
        db.add(approval)
        db.flush()
        approval_id = approval.id
    found = state["classification"]
    incident.severity, incident.category = found["severity"], found["category"][:50]
    incident.affected_services, incident.status = found["services"], status
    db.commit()
    return {"session_id": session.id, "status": status, "approval_id": approval_id,
            "agents": visited, "report": report}


@router.get("/incidents/{incident_id}/report")
def latest_report(incident_id: int, db: Session = Depends(get_db)) -> dict:
    query = select(InvestigationSession).where(InvestigationSession.incident_id == incident_id)
    session = db.scalars(query.order_by(InvestigationSession.id.desc())).first()
    if session is None:
        raise HTTPException(404, "No report yet")
    pending = select(Approval.id).where(Approval.session_id == session.id, Approval.status == "pending")
    logs = select(AgentExecutionLog.agent).where(AgentExecutionLog.session_id == session.id)
    return {"session_id": session.id, "status": session.status, "report": session.report,
            "approval_id": db.scalar(pending), "agents": db.scalars(logs.order_by(AgentExecutionLog.id)).all()}


@router.post("/approvals/{approval_id}/{decision}")
def decide(approval_id: int, decision: Literal["approve", "reject"],
           x_approval_key: str = Header(""), db: Session = Depends(get_db)) -> dict:
    """Records a human decision. OpsPilot never executes commands."""
    key = get_settings().approval_key
    if not key or not secrets.compare_digest(x_approval_key.encode(), key.encode()):
        raise HTTPException(401, "Missing or wrong approval key")
    approval = db.get(Approval, approval_id)
    if approval is None:
        raise HTTPException(404, "Approval not found")
    if approval.status != "pending":
        raise HTTPException(409, "Already decided")
    approval.status = "approved" if decision == "approve" else "rejected"
    session = db.get(InvestigationSession, approval.session_id)
    session.status = approval.status
    db.get(Incident, session.incident_id).status = approval.status
    db.commit()
    return {"id": approval.id, "status": approval.status}
