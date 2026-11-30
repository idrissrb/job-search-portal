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

# Low-confidence rule (contract, F2): below this confidence predict() returns "autre" (with the real confidence).
# Chosen on the 200 hand-checked offers (2026-11-30, model trained without them): 0.25 sends ~4 % of offers to
# "autre", accuracy on the kept ones 74.5 % -> 77 %, macro F1 0.754 -> 0.764 (best of 0 / 0.2 / … / 0.5).
CONFIDENCE_THRESHOLD = 0.25

@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.exists():
        return None
    import joblib
    return joblib.load(MODEL_PATH)


def model_version() -> str:
    """Version of the saved model + threshold, e.g. "tfidf-logreg-20261130-1015+t0.25"; "none" without model.
    The threshold is part of the version so that changing it makes the pipeline re-classify the offers."""
    model = _load_model()
    if model is None:
        return "none"
    return f"{getattr(model, 'model_info_', {}).get('model_version', 'unknown')}+t{CONFIDENCE_THRESHOLD}"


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
    conf = float(proba[best])
    if conf < CONFIDENCE_THRESHOLD:
        return AUTRE, conf
    return str(model.classes_[best]), conf
