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



@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.exists():
        return None
    import joblib
    return joblib.load(MODEL_PATH)


def model_version() -> str:
    """Version of the saved model (set by src.ml.train, e.g. "tfidf-logreg-20261130-1015"); "none" without model."""
    model = _load_model()
    if model is None:
        return "none"
    return getattr(model, "model_info_", {}).get("model_version", "unknown")


# Written by A's pipeline into the `model_version` column (contract v3). Read once at import;
# after retraining, restart the pipeline (or call model_version()) to pick up the new version.
MODEL_VERSION = model_version()


def predict(title: str, description: str | None = None) -> tuple[str, float]:
    model = _load_model()
    if model is None:
        return AUTRE, 0.0
    text = build_text(title, description)
    proba = model.predict_proba([text])[0]
    best = proba.argmax()
    return str(model.classes_[best]), float(proba[best])
