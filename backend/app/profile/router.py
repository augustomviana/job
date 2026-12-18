from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import llm
from ..config import UPLOAD_DIR
from ..db import get_db
from ..jobs.pipeline import rescore_all
from .diff import profile_diff
from .models import ProfileExtractionRecord, ProfileRecord, ResumeFile
from .reader import read_resume
from .schemas import Profile

router = APIRouter(prefix="/api/profile", tags=["perfil"])
MAX_UPLOAD = 10 * 1024 * 1024


def _resume_out(r: ResumeFile | None):
    if not r:
        return None
    return {"lang": r.lang, "filename": r.filename, "uploaded_at": r.uploaded_at, "chars": len(r.text),
            "text_method": r.text_method, "preview": r.text[:1500]}


@router.get("")
def get_profile(db: Session = Depends(get_db)):
    saved = db.get(ProfileRecord, 1)
    extr = db.get(ProfileExtractionRecord, 1)
    return {
        "profile": saved.data if saved else None,
        "updated_at": saved.updated_at if saved else None,
        "resumes": {lang: _resume_out(db.get(ResumeFile, lang)) for lang in ("pt", "en")},
        "last_extraction": extr.data if extr else None,
        "last_extraction_at": extr.created_at if extr else None,
    }


@router.post("/resume/{lang}")
async def upload_resume(lang: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    if lang not in ("pt", "en"):
        raise HTTPException(400, "Idioma deve ser 'pt' ou 'en'")
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(400, "Arquivo maior que 10 MB")
    name = Path(file.filename or "curriculo").name
    try:
        text, method = await read_resume(name, data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except llm.LLMError as e:
        raise HTTPException(502, f"PDF sem texto e o fallback no Gemini falhou: {e}")
    ext = name.rsplit(".", 1)[-1].lower()
    path = UPLOAD_DIR / f"curriculo_{lang}.{ext}"
    for old in UPLOAD_DIR.glob(f"curriculo_{lang}.*"):
        old.unlink(missing_ok=True)
    path.write_bytes(data)
    rec = db.get(ResumeFile, lang) or ResumeFile(lang=lang)
    rec.filename, rec.stored_path, rec.text, rec.text_method = name, str(path), text, method
    rec.uploaded_at = datetime.utcnow()
    db.merge(rec)
    db.commit()
    return _resume_out(db.get(ResumeFile, lang))


@router.get("/resume/{lang}/file")
def download_resume(lang: str, db: Session = Depends(get_db)):
    rec = db.get(ResumeFile, lang)
    if not rec or not Path(rec.stored_path).exists():
        raise HTTPException(404, "Currículo não enviado")
    return FileResponse(rec.stored_path, filename=rec.filename)


@router.post("/extract")
async def extract(db: Session = Depends(get_db)):
    pt, en = db.get(ResumeFile, "pt"), db.get(ResumeFile, "en")
    if not pt and not en:
        raise HTTPException(400, "Envie ao menos um currículo antes de extrair o perfil")
    try:
        result, usage = await llm.extract_profile(pt.text if pt else None, en.text if en else None)
    except llm.LLMError as e:
        raise HTTPException(502, str(e))
    data = result.model_dump()
    rec = db.get(ProfileExtractionRecord, 1) or ProfileExtractionRecord(id=1)
    rec.data, rec.created_at = data, datetime.utcnow()
    db.merge(rec)
    db.commit()
    saved = db.get(ProfileRecord, 1)
    return {
        "extracted": data["profile"],
        "divergences": data["divergences"],
        "diff": profile_diff(saved.data if saved else None, data["profile"]),
        "has_saved": saved is not None,
        "usage": usage,
    }


@router.put("")
def save_profile(profile: Profile, db: Session = Depends(get_db)):
    rec = db.get(ProfileRecord, 1) or ProfileRecord(id=1)
    rec.data, rec.updated_at = profile.model_dump(), datetime.utcnow()
    db.merge(rec)
    db.commit()
    n = rescore_all(db)
    return {"profile": rec.data, "rescored": n}
