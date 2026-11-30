"""Tests for src/ml/predict.py — run with: python -m pytest -q"""
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer

import src.ml.predict as predict_module
from src.ml.labels import CLASSES
from src.ml.preprocess import build_text, clean_texts


def test_fallback_without_model(monkeypatch, tmp_path):
    monkeypatch.setattr(predict_module, "MODEL_PATH", tmp_path / "missing.joblib")
    predict_module._load_model.cache_clear()
    assert predict_module.predict("Comptable", None) == ("autre", 0.0)
    assert predict_module.model_version() == "none"  # not the constant: it depends on the machine's saved model


def test_saved_pipeline_with_cleaning_predicts_codes(monkeypatch, tmp_path):
    offers = [
        ("Développeur Python", "Développement web Django, API REST", "info_telecom"),
        ("Ingénieur réseaux", "Administration réseaux Cisco, sécurité informatique", "info_telecom"),
        ("Comptable", "Tenue de la comptabilité, bilans, déclarations fiscales", "finance_compta"),
        ("Auditeur financier", "Audit des comptes, contrôle de gestion, fiscalité", "finance_compta"),
    ]
    X = [build_text(t, d) for t, d, _ in offers]
    y = [c for _, _, c in offers]
    model = make_pipeline(FunctionTransformer(clean_texts), TfidfVectorizer(), LogisticRegression())
    model.fit(X, y)
    path = tmp_path / "classifier.joblib"
    joblib.dump(model, path)

    monkeypatch.setattr(predict_module, "MODEL_PATH", path)
    predict_module._load_model.cache_clear()
    code, conf = predict_module.predict("Développeur Django", "Développement d'API web")
    assert code == "info_telecom" and code in CLASSES
    assert 0.5 < conf <= 1.0
    assert predict_module.predict("Comptable", None)[0] == "finance_compta"
    predict_module._load_model.cache_clear()


def test_low_confidence_returns_autre_with_real_confidence(monkeypatch, tmp_path):
    test_saved_pipeline_with_cleaning_predicts_codes(monkeypatch, tmp_path)  # writes tmp_path/classifier.joblib
    monkeypatch.setattr(predict_module, "MODEL_PATH", tmp_path / "classifier.joblib")
    predict_module._load_model.cache_clear()
    code, conf = predict_module.predict("Développeur Django", "Développement d'API web")
    monkeypatch.setattr(predict_module, "CONFIDENCE_THRESHOLD", conf + 0.01)
    assert predict_module.predict("Développeur Django", "Développement d'API web") == ("autre", conf)
    assert f"+t{conf + 0.01}+s" in predict_module.model_version()
    predict_module._load_model.cache_clear()


def test_predict_top2_secondary_domain(monkeypatch, tmp_path):
    test_saved_pipeline_with_cleaning_predicts_codes(monkeypatch, tmp_path)
    monkeypatch.setattr(predict_module, "MODEL_PATH", tmp_path / "classifier.joblib")
    predict_module._load_model.cache_clear()
    title, desc = "Développeur comptable", "API web et comptabilité"   # between the 2 classes of the toy model
    code, conf, code2, conf2 = predict_module.predict_top2(title, desc)
    assert (code, conf) == predict_module.predict(title, desc)          # same main class as predict()
    monkeypatch.setattr(predict_module, "SECONDARY_THRESHOLD", 0.0)
    _, _, code2, conf2 = predict_module.predict_top2(title, desc)
    assert code2 in CLASSES and code2 != code and 0 <= conf2 <= conf
    monkeypatch.setattr(predict_module, "SECONDARY_THRESHOLD", 1.01)
    assert predict_module.predict_top2(title, desc)[2:] == (None, None)
    monkeypatch.setattr(predict_module, "CONFIDENCE_THRESHOLD", 1.01)  # low confidence -> autre, no secondary
    assert predict_module.predict_top2(title, desc)[0::2] == ("autre", None)
    predict_module._load_model.cache_clear()


def test_predict_top2_without_model(monkeypatch, tmp_path):
    monkeypatch.setattr(predict_module, "MODEL_PATH", tmp_path / "missing.joblib")
    predict_module._load_model.cache_clear()
    assert predict_module.predict_top2("Comptable") == ("autre", 0.0, None, None)
    predict_module._load_model.cache_clear()
