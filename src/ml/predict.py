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

# Secondary domain (contract v3.2, I12): predict_top2() also returns the 2nd class when its probability is at least
# this value. Chosen on the 200 hand-checked offers (2026-11-30): ~10 % of offers get a 2nd domain; it is the true
# domain in 11 of the 43 errors of the main class and wrong in 8 cases (0.20: shown on 20 %, more noise than help).
SECONDARY_THRESHOLD = 0.25

@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.exists():
        return None
    import joblib
    return joblib.load(MODEL_PATH)


def model_version() -> str:
    """Version of the saved model + thresholds, e.g. "tfidf-logreg-20261130-1015+t0.25+s0.25"; "none" without
    model. The thresholds are part of the version so that changing one makes the pipeline re-classify the offers."""
    model = _load_model()
    if model is None:
        return "none"
    base = getattr(model, "model_info_", {}).get("model_version", "unknown")
    return f"{base}+t{CONFIDENCE_THRESHOLD}+s{SECONDARY_THRESHOLD}"


# Written by A's pipeline into the `model_version` column (contract v3). Read once at import;
# after retraining, restart the pipeline (or call model_version()) to pick up the new version.
MODEL_VERSION = model_version()


def predict(title: str, description: str | None = None) -> tuple[str, float]:
    code, conf, _, _ = predict_top2(title, description)
    return code, conf


def predict_top2(title: str, description: str | None = None) -> tuple[str, float, str | None, float | None]:
    """(main class, confidence, secondary class | None, its probability | None) — contract v3.2.

    The main class and confidence are exactly those of predict(). The secondary class is the 2nd most likely one,
    given only when its probability >= SECONDARY_THRESHOLD and the main class is not "autre" from the
    low-confidence rule."""
    model = _load_model()
    if model is None:
        return AUTRE, 0.0, None, None
    proba = model.predict_proba([build_text(title, description)])[0]
    first, second = proba.argsort()[::-1][:2]
    conf = float(proba[first])
    if conf < CONFIDENCE_THRESHOLD:
        return AUTRE, conf, None, None
    conf2 = float(proba[second])
    if conf2 < SECONDARY_THRESHOLD:
        return str(model.classes_[first]), conf, None, None
    return str(model.classes_[first]), conf, str(model.classes_[second]), conf2
