from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..collectors.ats import ATS_FETCHERS, parse_board_url
from ..collectors.base import CollectorError, http_client
from ..db import get_db
from .models import Company

router = APIRouter(prefix="/api/companies", tags=["empresas"])


class CompanyIn(BaseModel):
    name: str = Field(min_length=1)
    platform: Literal["greenhouse", "lever", "ashby"]
    slug: str = Field(min_length=1)
    notes: str = ""
    active: bool = True


class TestIn(BaseModel):
    platform: Literal["greenhouse", "lever", "ashby"]
    slug: str


class UrlIn(BaseModel):
    url: str


def _out(c: Company) -> dict:
    return {k: getattr(c, k) for k in ("id", "name", "platform", "slug", "notes", "active", "last_test_count",
                                       "last_test_error", "last_test_at", "created_at")}


async def test_board(platform: str, slug: str) -> dict:
    try:
        async with http_client() as client:
            jobs = await ATS_FETCHERS[platform](client, slug.strip(), "")
        return {"ok": True, "count": len(jobs), "sample": [j.title for j in jobs[:5]], "error": None}
    except CollectorError as e:
        return {"ok": False, "count": 0, "sample": [], "error": str(e)}
    except Exception as e:
        return {"ok": False, "count": 0, "sample": [], "error": f"{type(e).__name__}: {e}"}


@router.get("")
def list_companies(db: Session = Depends(get_db)):
    return [_out(c) for c in db.query(Company).order_by(Company.name).all()]


@router.post("/parse-url")
def parse_url(body: UrlIn):
    r = parse_board_url(body.url)
    if not r:
        raise HTTPException(400, "Não reconheci a URL. Exemplos: boards.greenhouse.io/empresa, "
                                 "jobs.lever.co/empresa, jobs.ashbyhq.com/empresa")
    return {"platform": r[0], "slug": r[1]}


@router.post("/test")
async def test(body: TestIn):
    return await test_board(body.platform, body.slug)


def _apply_test(c: Company, res: dict):
    c.last_test_count = res["count"] if res["ok"] else None
    c.last_test_error = res["error"]
    c.last_test_at = datetime.utcnow()


@router.post("")
async def create(body: CompanyIn, db: Session = Depends(get_db)):
    slug = body.slug.strip()
    if db.query(Company).filter_by(platform=body.platform, slug=slug).first():
        raise HTTPException(409, "Essa empresa já está cadastrada")
    res = await test_board(body.platform, slug)
    if not res["ok"]:
        raise HTTPException(400, f"Identificador não funcionou: {res['error']}")
    c = Company(name=body.name.strip(), platform=body.platform, slug=slug, notes=body.notes, active=body.active)
    _apply_test(c, res)
    db.add(c)
    db.commit()
    return {**_out(c), "test": res}


@router.put("/{cid}")
async def update(cid: int, body: CompanyIn, db: Session = Depends(get_db)):
    c = db.get(Company, cid)
    if not c:
        raise HTTPException(404, "Empresa não encontrada")
    slug = body.slug.strip()
    changed_board = (c.platform, c.slug) != (body.platform, slug)
    res = None
    if changed_board:
        res = await test_board(body.platform, slug)
        if not res["ok"]:
            raise HTTPException(400, f"Identificador não funcionou: {res['error']}")
        _apply_test(c, res)
    c.name, c.platform, c.slug, c.notes, c.active = body.name.strip(), body.platform, slug, body.notes, body.active
    db.commit()
    return {**_out(c), "test": res}


@router.post("/{cid}/retest")
async def retest(cid: int, db: Session = Depends(get_db)):
    c = db.get(Company, cid)
    if not c:
        raise HTTPException(404, "Empresa não encontrada")
    res = await test_board(c.platform, c.slug)
    _apply_test(c, res)
    db.commit()
    return {**_out(c), "test": res}


@router.delete("/{cid}")
def delete(cid: int, db: Session = Depends(get_db)):
    c = db.get(Company, cid)
    if not c:
        raise HTTPException(404, "Empresa não encontrada")
    db.delete(c)
    db.commit()
    return {"ok": True}
