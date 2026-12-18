"""Fontes gerais de vagas remotas (APIs públicas).
Atribuição: Remotive e Remote OK pedem link para a vaga original e menção à fonte; o painel mostra
'via Remotive' / 'via Remote OK' com o link original."""
from ..textutil import html_to_text
from .base import CollectorError, RawJob, get_json, parse_dt

REMOTIVE_QUERIES = [{"category": "data"}, {"search": "machine learning"}, {"search": "AI engineer"}]
HIMALAYAS_QUERIES = ["data scientist", "machine learning", "ai engineer", "data analyst", "analytics engineer"]
HIMALAYAS_PAGES = 2


async def fetch_remotive(client) -> list[RawJob]:
    out, seen, errors = [], set(), []
    for params in REMOTIVE_QUERIES:
        try:
            data = await get_json(client, "https://remotive.com/api/remote-jobs", params)
        except CollectorError as e:
            errors.append(str(e))
            continue
        for j in data.get("jobs", []):
            if j["id"] in seen:
                continue
            seen.add(j["id"])
            out.append(RawJob(
                source="remotive", source_job_id=str(j["id"]), company=j.get("company_name") or "",
                title=j.get("title") or "", url=j.get("url") or "",
                location=j.get("candidate_required_location") or "",
                description=html_to_text(j.get("description")), posted_at=parse_dt(j.get("publication_date")),
                extra={"salary": j.get("salary"), "attribution": "Remotive"},
            ))
    if errors and not out:
        raise CollectorError("; ".join(errors))
    return out


async def fetch_remoteok(client) -> list[RawJob]:
    data = await get_json(client, "https://remoteok.com/api")
    if not isinstance(data, list):
        raise CollectorError("formato inesperado da Remote OK")
    out = []
    for j in data[1:]:  # o primeiro item é o aviso legal
        if not j.get("id"):
            continue
        out.append(RawJob(
            source="remoteok", source_job_id=str(j["id"]), company=j.get("company") or "",
            title=j.get("position") or "", url=j.get("url") or "", location=j.get("location") or "",
            description=html_to_text(j.get("description")), posted_at=parse_dt(j.get("date")),
            extra={"tags": j.get("tags"), "attribution": "Remote OK"},
        ))
    return out


async def fetch_himalayas(client) -> list[RawJob]:
    out, seen, errors = [], set(), []
    for q in HIMALAYAS_QUERIES:
        for page in range(1, HIMALAYAS_PAGES + 1):
            try:
                # country=BR: vagas que aceitam Brasil ou sem restrição de país
                data = await get_json(client, "https://himalayas.app/jobs/api/search",
                                      {"q": q, "country": "BR", "page": page})
            except CollectorError as e:
                errors.append(f"{q} p{page}: {e}")
                break
            jobs = data.get("jobs", [])
            for j in jobs:
                gid = j.get("guid") or j.get("applicationLink")
                if not gid or gid in seen:
                    continue
                seen.add(gid)
                locs = j.get("locationRestrictions") or []
                out.append(RawJob(
                    source="himalayas", source_job_id=gid, company=j.get("companyName") or "",
                    title=j.get("title") or "", url=j.get("applicationLink") or gid,
                    location=", ".join(locs) if locs else "Worldwide",
                    description=html_to_text(j.get("description") or j.get("excerpt")),
                    posted_at=parse_dt(j.get("pubDate")),
                    extra={"seniority": j.get("seniority"), "attribution": "Himalayas"},
                ))
            if len(jobs) < 20:
                break
    if errors and not out:
        raise CollectorError("; ".join(errors[:3]))
    return out


GENERAL_COLLECTORS = {
    "remotive": fetch_remotive,
    "remoteok": fetch_remoteok,
    "himalayas": fetch_himalayas,
}
