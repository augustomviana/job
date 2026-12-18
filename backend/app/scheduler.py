"""Coleta agendada dentro do backend (APScheduler), nos horários definidos na tela de configurações."""
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

log = logging.getLogger("agenda")
scheduler = AsyncIOScheduler()


async def _scheduled_run():
    from .collectors.runner import run_collection

    log.info("Coleta agendada iniciada")
    await run_collection("agendada")


def reschedule(schedule) -> None:
    for job in scheduler.get_jobs():
        if job.id.startswith("coleta_"):
            job.remove()
    if not schedule.enabled:
        return
    for t in schedule.times:
        hh, mm = t.split(":")
        scheduler.add_job(_scheduled_run, CronTrigger(hour=int(hh), minute=int(mm)), id=f"coleta_{t}",
                          replace_existing=True, misfire_grace_time=3600, coalesce=True, max_instances=1)


def next_run_time():
    times = [j.next_run_time for j in scheduler.get_jobs() if j.id.startswith("coleta_") and j.next_run_time]
    return min(times) if times else None
