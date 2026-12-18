"""Executa uma coleta: todas as fontes em paralelo e isoladas (erro em uma não derruba as outras),
filtra por palavra-chave do título, deduplica, salva e avalia as pendentes."""
import asyncio
import logging
from datetime import datetime

from sqlalchemy import func

from ..companies.models import Company
from ..config import llm_concurrency
from ..db import SessionLocal
from ..jobs.models import Job, StatusChange
from ..jobs.pipeline import evaluate_job, get_profile, job_hash
from ..settings.service import get_settings
from .ats import ATS_FETCHERS
from .base import CollectorError, RawJob, http_client
from .general import GENERAL_COLLECTORS
from .keywords import build_matcher
from .models import CollectionRun

log = logging.getLogger("coleta")
_lock = asyncio.Lock()


def is_running() -> bool:
    return _lock.locked()


async def _run_source(name: str, coro) -> tuple[str, list[RawJob] | None, str | None]:
    try:
        return name, await coro, None
    except CollectorError as e:
        log.warning("Fonte %s falhou: %s", name, e)
        return name, None, str(e)
    except Exception as e:  # qualquer falha fica só nesta fonte
        log.warning("Fonte %s falhou: %s", name, e)
        return name, None, f"{type(e).__name__}: {e}"


def save_raw_jobs(db, raw: list[RawJob], match) -> tuple[int, int]:
    matched = new = 0
    for r in raw:
        if not match(r.title):
            continue
        matched += 1
        h = job_hash(r.company, r.title, r.url)
        if db.query(Job.id).filter(Job.hash == h).first():
            continue
        job = Job(hash=h, source=r.source, source_job_id=r.source_job_id, company=r.company[:200],
                  title=r.title[:300], url=r.url[:1000], location_raw=(r.location or "")[:500],
                  description=r.description, posted_at=r.posted_at, status="NOVA")
        job.history.append(StatusChange(from_status=None, to_status="NOVA", by="sistema"))
        db.add(job)
        db.flush()
        new += 1
    db.commit()
    return matched, new


async def evaluate_pending(db, limit: int, run: CollectionRun | None = None) -> dict:
    settings, profile = get_settings(db), get_profile(db)
    pending = (db.query(Job).filter(Job.extraction_status == "PENDENTE")
               .order_by(Job.collected_at.desc()).limit(limit).all())
    stats = {"evaluated": 0, "errors": 0, "tokens_in": 0, "tokens_out": 0, "skipped_no_key": 0}

    # Limita vagas simultâneas: cada uma segura uma conexão do banco enquanto espera o LLM.
    # Sem isso, centenas de tarefas esgotam o pool de conexões e o servidor trava.
    gate = asyncio.Semaphore(min(llm_concurrency(), 5))

    async def one(job_id: int):
        async with gate:
            await _one(job_id)

    async def _one(job_id: int):
        s = SessionLocal()
        try:
            job = s.get(Job, job_id)
            before_in, before_out = job.tokens_in, job.tokens_out
            await evaluate_job(s, job, settings, profile)
            if job.extraction_status == "PENDENTE":  # sem chave do Gemini: continua pendente
                stats["skipped_no_key"] += 1
                return
            stats["evaluated"] += 1
            stats["errors"] += job.extraction_status == "ERRO_EXTRACAO"
            stats["tokens_in"] += job.tokens_in - before_in
            stats["tokens_out"] += job.tokens_out - before_out
            if run is not None and stats["evaluated"] % 5 == 0:
                _update_run(run.id, evaluated=stats["evaluated"], extraction_errors=stats["errors"])
        finally:
            s.close()

    await asyncio.gather(*(one(j.id) for j in pending))
    return stats


def _update_run(run_id: int, **fields):
    s = SessionLocal()
    try:
        run = s.get(CollectionRun, run_id)
        for k, v in fields.items():
            setattr(run, k, v)
        s.commit()
    finally:
        s.close()


async def run_collection(trigger: str = "manual") -> int | None:
    if _lock.locked():
        return None
    async with _lock:
        db = SessionLocal()
        run = CollectionRun(trigger=trigger, status="RODANDO", sources={})
        db.add(run)
        db.commit()
        try:
            settings = get_settings(db)
            match = build_matcher(settings.keywords)
            companies = db.query(Company).filter(Company.active.is_(True)).all()
            async with http_client() as client:
                tasks = [_run_source(name, fn(client)) for name, fn in GENERAL_COLLECTORS.items()]
                tasks += [_run_source(f"{c.platform}:{c.slug}", ATS_FETCHERS[c.platform](client, c.slug, c.name))
                          for c in companies]
                results = await asyncio.gather(*tasks)

            sources, total_new = {}, 0
            for name, raw, err in results:
                if err:
                    sources[name] = {"fetched": 0, "matched": 0, "new": 0, "error": err}
                    continue
                matched, new = save_raw_jobs(db, raw, match)
                total_new += new
                sources[name] = {"fetched": len(raw), "matched": matched, "new": new, "error": None}
            run.sources, run.new_jobs = sources, total_new
            db.commit()

            stats = await evaluate_pending(db, settings.max_llm_per_run, run)
            run.evaluated, run.extraction_errors = stats["evaluated"], stats["errors"]
            run.tokens_in, run.tokens_out = stats["tokens_in"], stats["tokens_out"]
            run.pending_left = db.query(func.count(Job.id)).filter(Job.extraction_status == "PENDENTE").scalar()
            failed = [n for n, v in sources.items() if v["error"]]
            run.status = "CONCLUIDA"
            msgs = []
            if failed:
                msgs.append(f"Fontes com erro: {', '.join(failed)}")
            if stats["skipped_no_key"]:
                msgs.append(f"{stats['skipped_no_key']} vaga(s) aguardando a GEMINI_API_KEY no .env")
            run.message = " · ".join(msgs) or None
        except Exception as e:
            log.exception("Coleta falhou")
            run.status, run.message = "ERRO", f"{type(e).__name__}: {e}"[:1000]
        finally:
            run.finished_at = datetime.utcnow()
            db.commit()
            run_id = run.id
            db.close()
        return run_id
