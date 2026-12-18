from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base

SYSTEM_STATUSES = {"NOVA", "VERIFICAR", "INELEGIVEL"}
USER_STATUSES = {"CANDIDATEI", "ENTREVISTA", "RECUSADO", "OFERTA", "DESCARTEI"}
ALL_STATUSES = ["NOVA", "VERIFICAR", "INELEGIVEL", "CANDIDATEI", "ENTREVISTA", "RECUSADO", "OFERTA", "DESCARTEI"]


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    source: Mapped[str] = mapped_column(String(40), index=True)  # remotive, remoteok, himalayas, greenhouse:slug, manual...
    source_job_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    company: Mapped[str] = mapped_column(String(200), default="", index=True)
    title: Mapped[str] = mapped_column(String(300), default="")
    url: Mapped[str] = mapped_column(String(1000), default="")
    location_raw: Mapped[str] = mapped_column(String(500), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    posted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    manual: Mapped[bool] = mapped_column(Boolean, default=False)

    # Extração (LLM)
    extraction_status: Mapped[str] = mapped_column(String(20), default="PENDENTE", index=True)
    # PENDENTE | OK | ERRO_EXTRACAO | NAO_NECESSARIA (inelegível por regra: não gasta tokens)
    extraction: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    extraction_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    llm_model: Mapped[str | None] = mapped_column(String(80), nullable=True)

    # Elegibilidade
    eligibility: Mapped[str | None] = mapped_column(String(20), nullable=True)  # ELEGIVEL | INELEGIVEL | VERIFICAR
    eligibility_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    eligibility_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    eligibility_source: Mapped[str | None] = mapped_column(String(20), nullable=True)  # regra | llm

    # Nota (calculada em código)
    score: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    band: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)  # FORTE | MEDIA | FRACA
    score_detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(20), default="NOVA", index=True)
    status_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    history: Mapped[list["StatusChange"]] = relationship(
        back_populates="job", cascade="all, delete-orphan", order_by="StatusChange.changed_at"
    )


class StatusChange(Base):
    __tablename__ = "status_changes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    to_status: Mapped[str] = mapped_column(String(20))
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    by: Mapped[str] = mapped_column(String(10), default="usuario")  # usuario | sistema
    job: Mapped[Job] = relationship(back_populates="history")
