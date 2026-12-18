from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from .service import status

router = APIRouter(prefix="/api/calibration", tags=["calibração"])


@router.get("/status")
def calibration_status(db: Session = Depends(get_db)):
    return status(db)
