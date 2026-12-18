"""Quadros de vagas de empresas: Greenhouse, Lever, Ashby (APIs públicas de job board)."""
import re
from urllib.parse import parse_qs, urlparse

from ..textutil import html_to_text
from .base import CollectorError, RawJob, get_json, parse_dt

PLATFORMS = ("greenhouse", "lever", "ashby")


async def fetch_greenhouse(client, slug: str, company: str) -> list[RawJob]:
    data = await get_json(client, f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", {"content": "true"})
    out = []
    for j in data.get("jobs", []):
        offices = ", ".join(o.get("name", "") for o in j.get("offices") or [] if o.get("name"))
        loc = (j.get("location") or {}).get("name") or ""
        if offices and offices not in loc:
            loc = f"{loc} | {offices}" if loc else offices
        out.append(RawJob(
            source=f"greenhouse:{slug}", source_job_id=str(j["id"]), company=company or j.get("company_name") or slug,
            title=j.get("title") or "", url=j.get("absolute_url") or "", location=loc,
            description=html_to_text(j.get("content")),
            posted_at=parse_dt(j.get("first_published") or j.get("updated_at")),
        ))
    return out


async def _lever_get(client, slug: str):
    try:
        return await get_json(client, f"https://api.lever.co/v0/postings/{slug}", {"mode": "json"})
    except CollectorError as e:
        if "404" not in str(e):
            raise
        return await get_json(client, f"https://api.eu.lever.co/v0/postings/{slug}", {"mode": "json"})


async def fetch_lever(client, slug: str, company: str) -> list[RawJob]:
    data = await _lever_get(client, slug)
    if isinstance(data, dict) and data.get("ok") is False:
        raise CollectorError(f"Lever: {data.get('error')}")
    out = []
    for j in data:
        cats = j.get("categories") or {}
        locs = cats.get("allLocations") or [cats.get("location")]
        loc = ", ".join(l for l in locs if l)
        if j.get("workplaceType"):
            loc = f"{loc} ({j['workplaceType']})" if loc else j["workplaceType"]
        parts = [j.get("descriptionPlain") or html_to_text(j.get("description"))]
        for lst in j.get("lists") or []:
            parts.append(f"{lst.get('text', '')}\n{html_to_text(lst.get('content'))}")
        parts.append(j.get("additionalPlain") or "")
        out.append(RawJob(
            source=f"lever:{slug}", source_job_id=j["id"], company=company or slug, title=j.get("text") or "",
            url=j.get("hostedUrl") or "", location=loc, description="\n\n".join(p for p in parts if p).strip(),
            posted_at=parse_dt(j.get("createdAt")),
        ))
    return out


async def fetch_ashby(client, slug: str, company: str) -> list[RawJob]:
    data = await get_json(client, f"https://api.ashbyhq.com/posting-api/job-board/{slug}",
                          {"includeCompensation": "true"})
    if not isinstance(data, dict) or "jobs" not in data:
        raise CollectorError("resposta inesperada da Ashby (identificador inválido?)")
    out = []
    for j in data["jobs"]:
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""] + [s.get("location", "") for s in j.get("secondaryLocations") or []]
        loc = ", ".join(l for l in locs if l)
        if j.get("workplaceType"):
            loc += f" ({j['workplaceType']})"
        desc = j.get("descriptionPlain") or html_to_text(j.get("descriptionHtml"))
        comp = (j.get("compensation") or {}).get("compensationTierSummary")
        if comp:
            desc += f"\n\nCompensation: {comp}"
        out.append(RawJob(
            source=f"ashby:{slug}", source_job_id=j["id"], company=company or slug, title=(j.get("title") or "").strip(),
            url=j.get("jobUrl") or "", location=loc, description=desc, posted_at=parse_dt(j.get("publishedAt")),
        ))
    return out


ATS_FETCHERS = {"greenhouse": fetch_greenhouse, "lever": fetch_lever, "ashby": fetch_ashby}


def parse_board_url(url: str) -> tuple[str, str] | None:
    """URL da página de vagas -> (plataforma, slug). Ex.: https://boards.greenhouse.io/gitlab -> ('greenhouse','gitlab')."""
    url = url.strip()
    if not re.match(r"^https?://", url):
        url = "https://" + url
    u = urlparse(url)
    host = u.netloc.lower()
    parts = [p for p in u.path.split("/") if p]
    qs = parse_qs(u.query)
    if "greenhouse.io" in host:
        if "for" in qs:  # boards.greenhouse.io/embed/job_board?for=slug
            return "greenhouse", qs["for"][0]
        if host.startswith("boards-api.") and len(parts) >= 3 and parts[0] == "v1":
            return "greenhouse", parts[2]
        if parts and parts[0] != "embed":
            return "greenhouse", parts[0]
    if "lever.co" in host:
        if host.startswith("api.") and len(parts) >= 3:
            return "lever", parts[2]
        if parts:
            return "lever", parts[0]
    if "ashbyhq.com" in host:
        if host.startswith("api.") and len(parts) >= 3:
            return "ashby", parts[2]
        if parts:
            return "ashby", parts[0]
    return None
