"""Fase 2 (estrutura pronta, modelo ainda não treinado).

Ideia: quando houver >= 40 candidaturas com resultado conhecido, uma regressão logística aprende
componentes da nota -> recebeu resposta (sim/não) e converte a nota em probabilidade calibrada.

Definições usadas:
- Candidatura: vaga que passou por CANDIDATEI (está no histórico de status).
- Resultado conhecido:
    positivo (recebeu resposta) = chegou a ENTREVISTA ou OFERTA;
    negativo = RECUSADO sem entrevista, ou CANDIDATEI há mais de 30 dias sem nenhuma mudança (silêncio).
"""
import json
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from ..config import CALIBRATION_FILE
from ..jobs.models import Job

MIN_SAMPLES = 40
SILENCE_DAYS = 30
FEATURES = ["obrigatorias", "desejaveis", "senioridade", "dominio", "idioma", "anos"]


def labeled_samples(db: Session) -> list[dict]:
    out = []
    cutoff = datetime.utcnow() - timedelta(days=SILENCE_DAYS)
    for j in db.query(Job).filter(Job.score_detail.is_not(None)).all():
        statuses = [h.to_status for h in j.history]
        if "CANDIDATEI" not in statuses:
            continue
        if {"ENTREVISTA", "OFERTA"} & set(statuses):
            label = 1
        elif j.status == "RECUSADO":
            label = 0
        elif j.status == "CANDIDATEI" and j.status_updated_at and j.status_updated_at < cutoff:
            label = 0
        else:
            continue
        comps = j.score_detail["components"]
        out.append({"job_id": j.id, "x": [comps[f]["value"] for f in FEATURES], "y": label})
    return out


def status(db: Session) -> dict:
    samples = labeled_samples(db)
    applied = sum(1 for j in db.query(Job).all() if any(h.to_status == "CANDIDATEI" for h in j.history))
    model = json.loads(CALIBRATION_FILE.read_text(encoding="utf-8")) if CALIBRATION_FILE.exists() else None
    return {
        "applications": applied,
        "with_known_outcome": len(samples),
        "positives": sum(s["y"] for s in samples),
        "min_required": MIN_SAMPLES,
        "missing": max(0, MIN_SAMPLES - len(samples)),
        "ready_to_train": len(samples) >= MIN_SAMPLES,
        "model_trained": model is not None,
        "trained_at": model.get("trained_at") if model else None,
        "definition": "Resposta = chegou a ENTREVISTA ou OFERTA. Sem resposta = RECUSADO ou CANDIDATEI há "
                      f"mais de {SILENCE_DAYS} dias sem mudança.",
    }
