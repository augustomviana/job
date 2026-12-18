import copy
import re

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from .defaults import DEFAULT_SETTINGS
from .models import SettingRecord


class Weights(BaseModel):
    obrigatorias: float = Field(ge=0)
    desejaveis: float = Field(ge=0)
    senioridade: float = Field(ge=0)
    dominio: float = Field(ge=0)
    idioma: float = Field(ge=0)
    anos: float = Field(ge=0)


class SkillLevelValues(BaseModel):
    producao: float = Field(ge=0, le=1)
    projeto: float = Field(ge=0, le=1)
    estudado: float = Field(ge=0, le=1)


class Bands(BaseModel):
    forte: float = Field(ge=0, le=100)
    media: float = Field(ge=0, le=100)


class Penalties(BaseModel):
    senioridade_staff: float = Field(ge=0, le=1)
    idioma_fluente: float = Field(ge=0, le=1)


class Schedule(BaseModel):
    enabled: bool
    times: list[str]

    @field_validator("times")
    @classmethod
    def _check_times(cls, v: list[str]) -> list[str]:
        out = []
        for t in v:
            t = t.strip()
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
                raise ValueError(f"horário inválido: {t!r} (use HH:MM)")
            out.append(t)
        return sorted(set(out))


class AppSettings(BaseModel):
    weights: Weights
    skill_level_values: SkillLevelValues
    bands: Bands
    penalties: Penalties
    synonyms: dict[str, list[str]]
    keywords: list[str]
    schedule: Schedule
    max_llm_per_run: int = Field(ge=1, le=2000)

    @field_validator("keywords")
    @classmethod
    def _clean_kw(cls, v: list[str]) -> list[str]:
        seen, out = set(), []
        for k in v:
            k = k.strip().lower()
            if k and k not in seen:
                seen.add(k)
                out.append(k)
        if not out:
            raise ValueError("informe ao menos uma palavra-chave")
        return out

    @field_validator("synonyms")
    @classmethod
    def _clean_syn(cls, v: dict[str, list[str]]) -> dict[str, list[str]]:
        out = {}
        for k, aliases in v.items():
            k = k.strip().lower()
            if k:
                out[k] = sorted({a.strip().lower() for a in aliases if a.strip() and a.strip().lower() != k})
        return out


def get_settings(db: Session) -> AppSettings:
    data = copy.deepcopy(DEFAULT_SETTINGS)
    for rec in db.query(SettingRecord).all():
        data[rec.key] = rec.value
    return AppSettings.model_validate(data)


def save_settings(db: Session, new: AppSettings) -> AppSettings:
    for key, value in new.model_dump().items():
        rec = db.get(SettingRecord, key)
        if rec:
            rec.value = value
        else:
            db.add(SettingRecord(key=key, value=value))
    db.commit()
    return get_settings(db)


def default_settings() -> AppSettings:
    return AppSettings.model_validate(copy.deepcopy(DEFAULT_SETTINGS))
