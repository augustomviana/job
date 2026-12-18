"""Fase 2: treina a calibração (regressão logística) quando houver dados suficientes.

Uso (na pasta backend, com o ambiente ativado):
    .venv\\Scripts\\python -m app.calibration.train_calibration

Ainda NÃO é usado pela tela: hoje o sistema mostra só a nota de aderência. Este script existe para quando
você tiver >= 40 candidaturas com resultado conhecido; ele salva os coeficientes em data/calibration.json.
"""
import json
import sys
from datetime import datetime

from ..config import CALIBRATION_FILE
from ..db import SessionLocal
from .service import FEATURES, MIN_SAMPLES, labeled_samples


def main() -> int:
    db = SessionLocal()
    try:
        samples = labeled_samples(db)
    finally:
        db.close()
    if len(samples) < MIN_SAMPLES:
        print(f"Ainda não dá para treinar: {len(samples)} candidaturas com resultado conhecido; "
              f"faltam {MIN_SAMPLES - len(samples)}.")
        return 1
    ys = {s["y"] for s in samples}
    if len(ys) < 2:
        print("Todas as candidaturas têm o mesmo resultado; é preciso ter respostas positivas e negativas.")
        return 1
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_score

    X = [s["x"] for s in samples]
    y = [s["y"] for s in samples]
    model = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)
    auc = cross_val_score(model, X, y, cv=min(5, sum(y), len(y) - sum(y)), scoring="roc_auc").mean()
    model.fit(X, y)
    out = {
        "trained_at": datetime.utcnow().isoformat(),
        "n": len(samples),
        "positives": sum(y),
        "features": FEATURES,
        "coef": model.coef_[0].tolist(),
        "intercept": float(model.intercept_[0]),
        "cv_auc": float(auc),
    }
    CALIBRATION_FILE.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Calibração salva em {CALIBRATION_FILE} (n={len(samples)}, AUC validação cruzada={auc:.2f}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
