import asyncio

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..db import get_db
from ..jobs.models import Job
from .models import CollectionRun
from .runner import evaluate_pending, is_running, run_collection

router = APIRouter(prefix="/api/collect", tags=["coleta"])
_bg: set[asyncio.Task] = set()


def _run_out(r: CollectionRun) -> dict:
    return {k: getattr(r, k) for k in ("id", "trigger", "status", "started_at", "finished_at", "sources", "new_jobs",
                                       "evaluated", "extraction_errors", "pending_left", "tokens_in", "tokens_out",
                                       "message")}


@router.post("/run")
async def run_now():
    if is_running():
        return {"started": False, "message": "Já existe uma coleta em andamento"}
    task = asyncio.create_task(run_collection("manual"))
    _bg.add(task)
    task.add_done_callback(_bg.discard)
    await asyncio.sleep(0.2)
    return {"started": True}


@router.post("/evaluate-pending")
async def evaluate_now(db: Session = Depends(get_db)):
    """Avalia vagas PENDENTE sem coletar de novo (ex.: depois de colocar a chave do Gemini)."""
    from ..settings.service import get_settings

    stats = await evaluate_pending(db, get_settings(db).max_llm_per_run)
    return stats


@router.get("/status")
def status(db: Session = Depends(get_db)):
    from ..scheduler import next_run_time

    last = db.query(CollectionRun).order_by(CollectionRun.id.desc()).first()
    counts = dict(db.query(Job.extraction_status, func.count(Job.id)).group_by(Job.extraction_status).all())
    return {"running": is_running(), "last_run": _run_out(last) if last else None,
            "next_run": next_run_time(), "extraction_counts": counts}


@router.get("/runs")
def runs(db: Session = Depends(get_db)):
    return [_run_out(r) for r in db.query(CollectionRun).order_by(CollectionRun.id.desc()).limit(30).all()]
