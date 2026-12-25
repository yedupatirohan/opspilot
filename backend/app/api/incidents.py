import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Incident
from app.db.session import get_db
from app.schemas.incident import IncidentCreate, IncidentOut

router = APIRouter(prefix="/api/incidents", tags=["incidents"])
log = logging.getLogger(__name__)


@router.post("", response_model=IncidentOut, status_code=201)
def create_incident(body: IncidentCreate, db: Session = Depends(get_db)) -> Incident:
    incident = Incident(**body.model_dump())
    db.add(incident)
    db.commit()
    db.refresh(incident)
    log.info("incident created id=%s", incident.id)
    return incident


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    severity: Literal["low", "medium", "high", "critical"] | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[Incident]:
    query = select(Incident).order_by(Incident.id.desc()).limit(limit).offset(offset)
    if severity:
        query = query.where(Incident.severity == severity)
    return list(db.scalars(query))


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)) -> Incident:
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(404, "Incident not found")
    return incident
