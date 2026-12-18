"""Cliente Gemini. Única porta de entrada do LLM no sistema: só extrai, nunca dá nota."""
import asyncio
import json
import logging
import random

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from ..config import gemini_api_key, gemini_model, llm_concurrency
from .prompts import JOB_SYSTEM, PDF_TO_TEXT, PROFILE_SYSTEM
from .schema_util import inline_schema

log = logging.getLogger("llm")

MAX_JOB_CHARS = 14000  # corta descrições enormes (benefícios, EEO) para economizar tokens


class LLMError(Exception):
    pass


class MissingKeyError(LLMError):
    pass


class ExtractionError(LLMError):
    """JSON inválido duas vezes seguidas."""


_sem: asyncio.Semaphore | None = None
_sem_size = 0


def _semaphore() -> asyncio.Semaphore:
    global _sem, _sem_size
    n = llm_concurrency()
    if _sem is None or _sem_size != n:
        _sem, _sem_size = asyncio.Semaphore(n), n
    return _sem


def _client() -> genai.Client:
    key = gemini_api_key()
    if not key:
        raise MissingKeyError("GEMINI_API_KEY não configurada no arquivo .env")
    return genai.Client(api_key=key)


def _usage(resp) -> dict:
    u = getattr(resp, "usage_metadata", None)
    if not u:
        return {"in": 0, "out": 0}
    out = (u.candidates_token_count or 0) + (getattr(u, "thoughts_token_count", 0) or 0)
    return {"in": u.prompt_token_count or 0, "out": out}


async def _call(contents, config: types.GenerateContentConfig):
    """Chamada com novas tentativas para limite de taxa (429) e erros 5xx/rede."""
    client = _client()
    model = gemini_model()
    delay = 4.0
    async with _semaphore():
        for attempt in range(5):
            try:
                return await client.aio.models.generate_content(model=model, contents=contents, config=config)
            except genai_errors.APIError as e:
                code = getattr(e, "code", None) or 0
                if code in (429, 500, 502, 503, 504) and attempt < 4:
                    wait = delay * (2**attempt) + random.uniform(0, 1)
                    log.warning("Gemini %s, nova tentativa em %.0fs", code, wait)
                    await asyncio.sleep(wait)
                    continue
                if code in (400, 404) and "model" in str(e).lower():
                    raise LLMError(f"Modelo '{model}' recusado pela API: {e}. Confira GEMINI_MODEL no .env.") from e
                raise LLMError(f"Erro da API Gemini ({code}): {e}") from e
            except Exception as e:  # rede, timeout
                if attempt < 4:
                    await asyncio.sleep(delay * (2**attempt))
                    continue
                raise LLMError(f"Falha de comunicação com o Gemini: {e}") from e
    raise LLMError("Gemini indisponível após várias tentativas")


async def _structured(system: str, contents, model_cls: type[BaseModel]) -> tuple[BaseModel, dict]:
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=0,
        response_mime_type="application/json",
        response_json_schema=inline_schema(model_cls.model_json_schema()),
    )
    usage_total = {"in": 0, "out": 0}
    last_err = ""
    for _ in range(2):  # 1 tentativa + 1 nova tentativa se o JSON não validar
        resp = await _call(contents, config)
        u = _usage(resp)
        usage_total["in"] += u["in"]
        usage_total["out"] += u["out"]
        text = resp.text or ""
        try:
            return model_cls.model_validate(json.loads(text)), usage_total
        except (json.JSONDecodeError, ValidationError) as e:
            last_err = str(e)[:500]
            log.warning("JSON inválido do LLM: %s", last_err)
    err = ExtractionError(f"JSON inválido após 2 tentativas: {last_err}")
    err.usage = usage_total  # type: ignore[attr-defined]
    raise err


async def extract_requirements(text: str):
    """Texto da vaga -> JobRequirements validado. O uso de tokens fica em resultado._usage."""
    from ..jobs.schemas import JobRequirements

    body = text if len(text) <= MAX_JOB_CHARS else text[:MAX_JOB_CHARS] + "\n[...texto cortado...]"
    req, usage = await _structured(JOB_SYSTEM, f"ANÚNCIO DA VAGA:\n\n{body}", JobRequirements)
    req._usage = {**usage, "model": gemini_model()}
    return req


async def extract_profile(pt_text: str | None, en_text: str | None):
    from ..profile.schemas import ProfileExtraction

    parts = []
    if pt_text:
        parts.append(f"=== CURRÍCULO EM PORTUGUÊS ===\n{pt_text[:30000]}")
    if en_text:
        parts.append(f"=== CURRÍCULO EM INGLÊS ===\n{en_text[:30000]}")
    result, usage = await _structured(PROFILE_SYSTEM, "\n\n".join(parts), ProfileExtraction)
    return result, usage


async def pdf_to_text(pdf_bytes: bytes) -> str:
    """Fallback para PDF sem camada de texto (escaneado): o Gemini lê o PDF e transcreve."""
    config = types.GenerateContentConfig(temperature=0)
    contents = [types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"), PDF_TO_TEXT]
    resp = await _call(contents, config)
    return (resp.text or "").strip()
