import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .calibration.router import router as calibration_router
from .collectors import models as _collector_models  # noqa: F401  (registra tabelas)
from .collectors.router import router as collect_router
from .companies.router import router as companies_router
from .db import Base, SessionLocal, engine
from .jobs.router import router as jobs_router
from .profile.router import router as profile_router
from .scheduler import reschedule, scheduler
from .settings import models as _settings_models  # noqa: F401
from .settings.router import router as settings_router
from .settings.service import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        # coleta que ficou "RODANDO" porque o backend foi fechado no meio
        from .collectors.models import CollectionRun

        for r in db.query(CollectionRun).filter(CollectionRun.status == "RODANDO").all():
            r.status, r.message = "ERRO", "Interrompida (backend foi encerrado durante a coleta)"
        db.commit()
        reschedule(get_settings(db).schedule)
    finally:
        db.close()
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="job-matcher", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])

for r in (profile_router, companies_router, jobs_router, collect_router, settings_router, calibration_router):
    app.include_router(r)


@app.get("/api/health")
def health():
    return {"ok": True, "gemini_key_configured": bool(config.gemini_api_key()), "gemini_model": config.gemini_model()}
