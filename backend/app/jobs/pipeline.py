"""Avaliação de uma vaga: regras de elegibilidade -> (se preciso) LLM -> elegibilidade final -> nota em código."""
import hashlib
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from .. import llm
from ..eligibility.rules import INELEGIVEL, REMOTE_BOARDS, check_rules, decide
from ..profile.models import ProfileRecord
from ..scoring.engine import compute_score, recommendation
from ..settings.service import AppSettings, get_settings
from ..textutil import norm
from .models import SYSTEM_STATUSES, Job, StatusChange

log = logging.getLogger("pipeline")


def job_hash(company: str, title: str, url: str) -> str:
    return hashlib.sha256(f"{norm(company)}|{norm(title)}|{(url or '').strip().lower()}".encode()).hexdigest()


def get_profile(db: Session) -> dict | None:
    rec = db.get(ProfileRecord, 1)
    return rec.data if rec else None


def _set_system_status(job: Job, new: str) -> None:
    """O sistema só mexe no status enquanto você não mudou manualmente (CANDIDATEI etc.)."""
    if job.status not in SYSTEM_STATUSES or job.status == new:
        return
    job.history.append(StatusChange(from_status=job.status, to_status=new, by="sistema"))
    job.status = new
    job.status_updated_at = datetime.utcnow()


def apply_score(job: Job, profile: dict | None, settings: AppSettings) -> None:
    """Recalcula elegibilidade + nota a partir do que já está guardado. Não chama o LLM."""
    elig = decide(job.title, job.location_raw, job.description,
                  job.extraction if job.extraction_status == "OK" else None, job.source in REMOTE_BOARDS)
    job.eligibility = elig.status
    job.eligibility_reason = elig.reason
    job.eligibility_snippet = elig.snippet
    job.eligibility_source = elig.source

    if elig.status == INELEGIVEL:
        job.score, job.band = 0.0, "FRACA"
        job.score_detail = None
        job.recommendation = recommendation(None, elig.status, elig.reason)
        _set_system_status(job, "INELEGIVEL")
        return

    _set_system_status(job, "VERIFICAR" if elig.status == "VERIFICAR" else "NOVA")
    if job.extraction_status != "OK" or not profile:
        job.score = job.band = job.score_detail = None
        job.recommendation = None if profile else "Salve seu perfil na tela 'Meu perfil' para calcular a nota."
        return
    result = compute_score(job.extraction, profile, settings)
    job.score, job.band, job.score_detail = result["score"], result["band"], result
    job.recommendation = recommendation(result, elig.status, elig.reason)


async def evaluate_job(db: Session, job: Job, settings: AppSettings | None = None,
                       profile: dict | None = None, force_llm: bool = False) -> None:
    settings = settings or get_settings(db)
    profile = profile if profile is not None else get_profile(db)

    rule = check_rules(job.title, job.location_raw, job.description, job.source in REMOTE_BOARDS)
    if rule.status == INELEGIVEL and not force_llm:
        job.extraction_status = "NAO_NECESSARIA"  # eliminada por regra: não gasta tokens
        apply_score(job, profile, settings)
        db.commit()
        return

    text = f"Título: {job.title}\nEmpresa: {job.company}\nLocal: {job.location_raw}\n\n{job.description}"
    try:
        req = await llm.extract_requirements(text)
        usage = req._usage
        job.extraction = req.model_dump()
        job.extraction_status = "OK"
        job.extraction_error = None
        job.tokens_in += usage.get("in", 0)
        job.tokens_out += usage.get("out", 0)
        job.llm_model = usage.get("model")
        if not job.company and req.company:
            job.company = req.company[:200]
        if not job.title and req.title:
            job.title = req.title[:300]
    except llm.ExtractionError as e:
        u = getattr(e, "usage", {})
        job.tokens_in += u.get("in", 0)
        job.tokens_out += u.get("out", 0)
        job.extraction_status, job.extraction_error = "ERRO_EXTRACAO", str(e)
    except llm.MissingKeyError as e:
        job.extraction_status, job.extraction_error = "PENDENTE", str(e)  # avalia depois, quando houver chave
    except llm.LLMError as e:
        job.extraction_status, job.extraction_error = "ERRO_EXTRACAO", str(e)
    apply_score(job, profile, settings)
    db.commit()


def rescore_all(db: Session) -> int:
    settings, profile = get_settings(db), get_profile(db)
    n = 0
    for job in db.query(Job).filter(Job.extraction_status.in_(["OK", "NAO_NECESSARIA", "ERRO_EXTRACAO"])).all():
        if job.extraction_status == "NAO_NECESSARIA":
            rule = check_rules(job.title, job.location_raw, job.description, job.source in REMOTE_BOARDS)
            if rule.status != INELEGIVEL:
                # a regra mudou e a vaga deixou de ser eliminada: precisa passar pelo LLM
                job.extraction_status = "PENDENTE"
                n += 1
                continue
        apply_score(job, profile, settings)
        n += 1
    db.commit()
    return n
