from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.citations import terms
from app.db.models import Approval, Incident
from app.db.session import get_db

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/analytics/overview")
def overview(db: Session = Depends(get_db)) -> dict:
    incidents = db.scalars(select(Incident)).all()
    return {
        "total": len(incidents),
        "by_severity": Counter(i.severity or "unclassified" for i in incidents),
        "by_status": Counter(i.status for i in incidents),
        "approvals": Counter(db.scalars(select(Approval.status)).all()),
    }


@router.get("/incidents/{incident_id}/similar")
def similar(incident_id: int, db: Session = Depends(get_db)) -> list[dict]:
    """Past incidents that share words with this one, best first."""
    current = db.get(Incident, incident_id)
    if current is None:
        raise HTTPException(404, "Incident not found")
    wanted = terms(f"{current.title} {current.description}")
    matches = []
    for other in db.scalars(select(Incident).where(Incident.id != incident_id)):
        found = terms(f"{other.title} {other.description}")
        score = round(len(wanted & found) / (len(wanted | found) or 1), 2)
        if score >= 0.2:
            matches.append({"id": other.id, "title": other.title, "status": other.status, "score": score})
    return sorted(matches, key=lambda m: m["score"], reverse=True)[:5]
