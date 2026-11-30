"""Tests for src/ml/train.py on synthetic offers — run with: python -m pytest -q"""
import numpy as np
import pandas as pd
import pytest

import src.ml.predict as predict_module
from src.ml.baselines import KeywordClassifier, LabelEncodedXGB
from src.ml.labels import CLASSES
from src.ml.preprocess import build_text
from src.ml.train import load_offers, mark_duplicates, prepare, run
from tests.fake_offers import make_offers, write_csvs


def test_nan_inputs_from_pandas():
    assert build_text("Comptable", np.nan, title_weight=1) == "Comptable"
    assert build_text(np.nan, np.nan) == ""


def test_duplicates_follow_contract_rule():
    """Contract v3.2, computed by src.db (same code as the pipeline)."""
    df = pd.DataFrame({
        "id": ["keejob:1", "farojob:2", "tanitjobs:3", "keejob:4", "tanitjobs:5", "tanitjobs:6", "keejob:7",
               "farojob:2"],
        "title": ["Comptable", "COMPTABLE ", "Comptable", "Comptable", "Comptable (H/F) | Gabès",
                  "Comptable (H/F) | Sfax", "Comptable", "COMPTABLE "],
        "company": ["Délice", "delice", None, "Délice", "Délice", "Délice", "Délice", "delice"],
        "governorate": [None, None, None, None, "Gabès", "Sfax", None, None],
        "date_posted": ["2026-11-20", "2026-11-20", "2026-11-20", "2026-11-21", "2026-11-10", "2026-11-10",
                        "2026-09-01", "2026-11-20"],
        "scraped_at": ["2026-11-29 10:00", "2026-11-29 09:00", "2026-11-29 08:00", "2026-11-29 07:00",
                       "2026-11-29 11:00", "2026-11-29 12:00", "2026-11-29 13:00", "2026-11-29 14:00"],
    }, index=[10, 11, 12, 13, 14, 15, 16, 17])
    dup = mark_duplicates(df)
    # keejob:4 is scraped first -> original. keejob:1, farojob:2 (1 day apart) and tanitjobs:5 ("(H/F) | Gabès")
    # are copies; tanitjobs:6 is the same ad for another city (the original now has Gabès) -> a new original.
    # NULL company never a duplicate; > 30 days apart -> not a duplicate; a repeated id is a copy.
    assert dup.to_dict() == {10: True, 11: True, 12: False, 13: False, 14: True, 15: False, 16: False, 17: True}


def test_prepare_labels_dedupes_and_uses_manual_labels(tmp_path):
    df = make_offers(300, seed=1)
    manual = tmp_path / "labels_checked.csv"
    pd.DataFrame({"id": [df.loc[0, "id"]], "label": ["rh"]}).to_csv(manual, index=False)
    out = prepare(df, manual_labels=manual)
    assert len(out) < len(df)
    assert set(out["label"]) <= set(CLASSES)
    assert out["text"].str.strip().ne("").all()
    row = out[out["id"] == df.loc[0, "id"]]
    if len(row):  # the row may have been dropped as a duplicate
        assert row["label"].item() == "rh" and row["label_origin"].item() == "manual"


def test_manual_labels_must_be_codes(tmp_path):
    manual = tmp_path / "labels_checked.csv"
    pd.DataFrame({"id": ["x"], "label": ["Ressources Humaines"]}).to_csv(manual, index=False)
    with pytest.raises(ValueError):
        prepare(make_offers(100), manual_labels=manual)


def test_wrappers_keep_string_labels():
    X = ["developpeur python web", "comptable fiscalite bilan", "developpeur java api", "comptable audit"]
    y = ["info_telecom", "finance_compta", "info_telecom", "finance_compta"]
    kw = KeywordClassifier().fit(X, y)
    assert list(kw.predict(["developpeur react", "rien"])) == ["info_telecom", "finance_compta"]
    from sklearn.feature_extraction.text import TfidfVectorizer
    v = TfidfVectorizer().fit(X)
    xgb = LabelEncodedXGB(n_estimators=10).fit(v.transform(X), y)
    assert set(xgb.classes_) == set(y) and set(xgb.predict(v.transform(X))) <= set(y)


def test_full_run_saves_model_usable_by_predict(tmp_path, monkeypatch):
    data = write_csvs(tmp_path / "data", n=450)
    assert len(load_offers(str(data / "*.csv"))) > 450
    out = run(data=str(data / "*.csv"), model_names=["baseline_majority", "baseline_keywords", "logreg", "nb"],
              cv=3, models_dir=tmp_path / "models", reports_dir=tmp_path / "reports", manual_labels=None)
    assert out["best"] in {"logreg", "nb"}  # baselines are never picked as the final model
    assert set(out["results"]["model"]) == {"baseline_majority", "baseline_keywords", "logreg", "nb"}
    assert (tmp_path / "reports" / "model_comparison.csv").exists()

    monkeypatch.setattr(predict_module, "MODEL_PATH", tmp_path / "models" / "classifier.joblib")
    predict_module._load_model.cache_clear()
    assert predict_module.model_version().startswith(f"tfidf-{out['best']}-")
    code, conf = predict_module.predict("Comptable confirmé", "tenue de la comptabilité et déclarations fiscales")
    assert code == "finance_compta" and 0 < conf <= 1
    predict_module._load_model.cache_clear()
