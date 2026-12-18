import csv
import hashlib
import io
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..db import get_db
from .models import ALL_STATUSES, Job, StatusChange
from .pipeline import evaluate_job

router = APIRouter(prefix="/api/jobs", tags=["vagas"])

ATTRIBUTION = {"remotive": "Remotive", "remoteok": "Remote OK", "himalayas": "Himalayas"}


def _summary(j: Job) -> dict:
    d = j.score_detail or {}
    return {
        "id": j.id, "title": j.title, "company": j.company, "source": j.source,
        "attribution": ATTRIBUTION.get(j.source), "url": j.url, "location": j.location_raw,
        "posted_at": j.posted_at, "collected_at": j.collected_at, "manual": j.manual,
        "score": j.score, "band": j.band, "status": j.status, "status_updated_at": j.status_updated_at,
        "eligibility": j.eligibility, "eligibility_reason": j.eligibility_reason,
        "extraction_status": j.extraction_status, "recommendation": j.recommendation,
        "top_gaps": [g["text"] for g in d.get("top_gaps", [])],
        "seniority": (j.extraction or {}).get("seniority"),
    }


def _detail(j: Job) -> dict:
    return {
        **_summary(j),
        "description": j.description,
        "eligibility_snippet": j.eligibility_snippet, "eligibility_source": j.eligibility_source,
        "extraction": j.extraction, "extraction_error": j.extraction_error,
        "score_detail": j.score_detail, "tokens_in": j.tokens_in, "tokens_out": j.tokens_out,
        "llm_model": j.llm_model,
        "history": [{"from": h.from_status, "to": h.to_status, "at": h.changed_at, "by": h.by} for h in j.history],
        "statuses": ALL_STATUSES,
    }


def _filtered(db: Session, q, band, source, company, status, date_from, date_to, extraction_status):
    query = db.query(Job)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Job.title.ilike(like), Job.company.ilike(like), Job.location_raw.ilike(like)))
    if band:
        query = query.filter(Job.band.in_(band.split(",")))
    if source:
        srcs = source.split(",")
        query = query.filter(or_(*[Job.source == s if ":" in s or s in ATTRIBUTION or s == "manual"
                                   else Job.source.like(f"{s}:%") for s in srcs]))
    if company:
        query = query.filter(Job.company == company)
    if status:
        query = query.filter(Job.status.in_(status.split(",")))
    if extraction_status:
        query = query.filter(Job.extraction_status.in_(extraction_status.split(",")))
    if date_from:
        query = query.filter(Job.collected_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        query = query.filter(Job.collected_at < datetime.combine(date_to + timedelta(days=1), datetime.min.time()))
    return query.order_by(Job.score.is_(None), Job.score.desc(), Job.collected_at.desc())


@router.get("")
def list_jobs(
    q: str | None = None, band: str | None = None, source: str | None = None, company: str | None = None,
    status: str | None = None, date_from: date | None = None, date_to: date | None = None,
    extraction_status: str | None = None, limit: int = Query(300, le=5000), offset: int = 0,
    db: Session = Depends(get_db),
):
    query = _filtered(db, q, band, source, company, status, date_from, date_to, extraction_status)
    total = query.count()
    return {"total": total, "items": [_summary(j) for j in query.offset(offset).limit(limit).all()]}


@router.get("/facets")
def facets(db: Session = Depends(get_db)):
    sources = [s for (s,) in db.query(Job.source).distinct().order_by(Job.source)]
    companies = [c for (c,) in db.query(Job.company).filter(Job.company != "").distinct().order_by(Job.company)]
    counts = dict(db.query(Job.status, func.count(Job.id)).group_by(Job.status).all())
    return {"sources": sources, "companies": companies, "status_counts": counts, "statuses": ALL_STATUSES}


@router.get("/export.csv")
def export_csv(
    q: str | None = None, band: str | None = None, source: str | None = None, company: str | None = None,
    status: str | None = None, date_from: date | None = None, date_to: date | None = None,
    extraction_status: str | None = None, db: Session = Depends(get_db),
):
    rows = _filtered(db, q, band, source, company, status, date_from, date_to, extraction_status).all()
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["nota", "faixa", "status", "elegibilidade", "motivo_elegibilidade", "titulo", "empresa", "local",
                "fonte", "url", "lacunas", "recomendacao", "coletada_em", "status_atualizado_em"])
    for j in rows:
        gaps = " | ".join(g["text"] for g in (j.score_detail or {}).get("top_gaps", []))
        w.writerow([f"{j.score:.1f}".replace(".", ",") if j.score is not None else "", j.band or "", j.status,
                    j.eligibility or "", j.eligibility_reason or "", j.title, j.company, j.location_raw,
                    j.source, j.url, gaps, j.recommendation or "",
                    j.collected_at.strftime("%Y-%m-%d %H:%M") if j.collected_at else "",
                    j.status_updated_at.strftime("%Y-%m-%d %H:%M") if j.status_updated_at else ""])
    data = "﻿" + buf.getvalue()  # BOM: o Excel abre com acentos certos
    name = f"vagas_{datetime.now():%Y%m%d_%H%M}.csv"
    return StreamingResponse(iter([data]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)):
    j = db.get(Job, job_id)
    if not j:
        raise HTTPException(404, "Vaga não encontrada")
    return _detail(j)


class StatusIn(BaseModel):
    status: str


@router.patch("/{job_id}/status")
def set_status(job_id: int, body: StatusIn, db: Session = Depends(get_db)):
    j = db.get(Job, job_id)
    if not j:
        raise HTTPException(404, "Vaga não encontrada")
    if body.status not in ALL_STATUSES:
        raise HTTPException(400, f"Status inválido. Use: {', '.join(ALL_STATUSES)}")
    if body.status != j.status:
        j.history.append(StatusChange(from_status=j.status, to_status=body.status, by="usuario"))
        j.status = body.status
        j.status_updated_at = datetime.utcnow()
        db.commit()
    return _detail(j)


@router.post("/{job_id}/retry")
async def retry(job_id: int, db: Session = Depends(get_db)):
    j = db.get(Job, job_id)
    if not j:
        raise HTTPException(404, "Vaga não encontrada")
    j.extraction_status = "PENDENTE"
    await evaluate_job(db, j, force_llm=True)
    return _detail(j)


class ManualIn(BaseModel):
    text: str = Field(min_length=50, description="Texto completo da vaga")
    url: str = ""
    title: str = ""
    company: str = ""


@router.post("/manual")
async def manual(body: ManualIn, db: Session = Depends(get_db)):
    key = body.url.strip().lower() or " ".join(body.text.split())[:3000]
    h = hashlib.sha256(f"manual|{key}".encode()).hexdigest()
    j = db.query(Job).filter(Job.hash == h).first()
    if not j:
        j = Job(hash=h, source="manual", manual=True, status="NOVA")
        j.history.append(StatusChange(from_status=None, to_status="NOVA", by="sistema"))
        db.add(j)
    j.description, j.url = body.text.strip(), body.url.strip()
    j.title = body.title.strip() or j.title or ""
    j.company = body.company.strip() or j.company or ""
    j.location_raw = j.location_raw or ""
    j.extraction_status = "PENDENTE"
    db.commit()
    # Na entrada manual o LLM sempre roda (precisa do título/empresa), mas a regra de elegibilidade continua valendo.
    await evaluate_job(db, j, force_llm=True)
    if j.extraction and not j.title:
        j.title = j.extraction.get("title") or "Vaga colada"
        db.commit()
    return _detail(j)
