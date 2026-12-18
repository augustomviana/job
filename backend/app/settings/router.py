from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..jobs.pipeline import rescore_all
from .service import AppSettings, default_settings, get_settings, save_settings

router = APIRouter(prefix="/api/settings", tags=["configurações"])


@router.get("")
def read(db: Session = Depends(get_db)):
    return {"settings": get_settings(db), "defaults": default_settings()}


@router.put("")
def write(body: AppSettings, db: Session = Depends(get_db)):
    from ..scheduler import reschedule

    saved = save_settings(db, body)
    n = rescore_all(db)  # pesos/sinônimos mudaram: recalcula sem chamar o LLM
    reschedule(saved.schedule)
    return {"settings": saved, "rescored": n}
