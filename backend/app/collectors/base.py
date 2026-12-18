from dataclasses import dataclass, field
from datetime import datetime, timezone

import httpx

USER_AGENT = "job-matcher/1.0 (uso pessoal; busca de vagas)"


@dataclass
class RawJob:
    source: str
    source_job_id: str
    company: str
    title: str
    url: str
    location: str
    description: str
    posted_at: datetime | None = None
    extra: dict = field(default_factory=dict)


class CollectorError(Exception):
    pass


def http_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(40.0, connect=15.0),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        follow_redirects=True,
    )


async def get_json(client: httpx.AsyncClient, url: str, params: dict | None = None):
    try:
        r = await client.get(url, params=params)
    except httpx.HTTPError as e:
        raise CollectorError(f"falha de rede: {type(e).__name__}: {e}") from e
    if r.status_code == 429:
        raise CollectorError("limite de taxa atingido (HTTP 429); tente mais tarde")
    if r.status_code == 404:
        raise CollectorError("não encontrado (HTTP 404): confira o identificador")
    if r.status_code >= 400:
        raise CollectorError(f"HTTP {r.status_code}: {r.text[:200]}")
    try:
        return r.json()
    except ValueError as e:
        raise CollectorError("resposta não é JSON (identificador inválido?)") from e


def parse_dt(value) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        if isinstance(value, (int, float)):
            v = value / 1000 if value > 1e11 else value
            return datetime.fromtimestamp(v, tz=timezone.utc).replace(tzinfo=None)
        s = str(value).replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt
    except (ValueError, OSError, OverflowError):
        return None
