from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Row:
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class User(Row, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="engineer")


class Incident(Row, Base):
    __tablename__ = "incidents"
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)
    severity: Mapped[str | None] = mapped_column(String(10), index=True)
    category: Mapped[str | None] = mapped_column(String(50))
    affected_services: Mapped[list] = mapped_column(JSON, default=list)
    sessions: Mapped[list["InvestigationSession"]] = relationship(cascade="all, delete-orphan")


class InvestigationSession(Row, Base):
    __tablename__ = "investigation_sessions"
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="running")
    report: Mapped[dict | None] = mapped_column(JSON)
    confidence: Mapped[float | None]


class SessionChild(Row):
    session_id: Mapped[int] = mapped_column(ForeignKey("investigation_sessions.id"), index=True)


class AgentExecutionLog(SessionChild, Base):
    __tablename__ = "agent_execution_logs"
    agent: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20))
    detail: Mapped[str | None] = mapped_column(Text)


class KnowledgeDocument(Row, Base):
    __tablename__ = "knowledge_documents"
    filename: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="pending")


class RetrievedReference(SessionChild, Base):
    __tablename__ = "retrieved_references"
    document_id: Mapped[int] = mapped_column(ForeignKey("knowledge_documents.id"))
    page: Mapped[int | None]
    excerpt: Mapped[str] = mapped_column(Text)
    score: Mapped[float]


class Recommendation(SessionChild, Base):
    __tablename__ = "recommendations"
    step: Mapped[int]
    action: Mapped[str] = mapped_column(Text)
    risky: Mapped[bool] = mapped_column(default=False)
    verified: Mapped[bool] = mapped_column(default=False)


class Approval(SessionChild, Base):
    __tablename__ = "approvals"
    status: Mapped[str] = mapped_column(String(20), default="pending")
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    comment: Mapped[str | None] = mapped_column(Text)
