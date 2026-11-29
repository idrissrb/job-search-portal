"""Domain prediction for a job offer. Owner: Person B (Idriss).

Contract (docs/DATA_CONTRACT.md): predict(title, description) -> (domain, confidence).
Falls back to ("Autre", 0.0) until models/classifier.joblib exists, so the pipeline runs from day 1.
"""
from functools import lru_cache
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "classifier.joblib"

# Written by A's pipeline into the `model_version` column. Set a real name (e.g. "tfidf-logreg-v1")
# when a model is saved; "none" while no model exists.
MODEL_VERSION = "none"


@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.exists():
        return None
    import joblib
    return joblib.load(MODEL_PATH)


def predict(title: str, description: str) -> tuple[str, float]:
    model = _load_model()
    if model is None:
        return "Autre", 0.0
    text = f"{title or ''} {description or ''}"
    proba = model.predict_proba([text])[0]
    best = proba.argmax()
    return str(model.classes_[best]), float(proba[best])
