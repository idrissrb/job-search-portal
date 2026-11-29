"""Domain prediction for a job offer. Owner: Person B (Idriss).

Contract v3 (docs/DATA_CONTRACT.md): predict(title, description) -> (class code, confidence).
Falls back to ("autre", 0.0) until models/classifier.joblib exists, so the pipeline runs from day 1.
The saved model is a sklearn Pipeline whose first step is preprocess.clean_texts, so it takes raw text.
"""
from functools import lru_cache
from pathlib import Path

from src.ml.labels import AUTRE
from src.ml.preprocess import build_text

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


def predict(title: str, description: str | None = None) -> tuple[str, float]:
    model = _load_model()
    if model is None:
        return AUTRE, 0.0
    text = build_text(title, description)
    proba = model.predict_proba([text])[0]
    best = proba.argmax()
    return str(model.classes_[best]), float(proba[best])
