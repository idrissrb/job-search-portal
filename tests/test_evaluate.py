"""Tests for src/ml/evaluate.py on synthetic offers."""
import json

import pandas as pd

from src.ml.evaluate import gold_split, run
from tests.fake_offers import write_csvs


def test_gold_offers_are_never_in_train_and_report_is_written(tmp_path):
    data = write_csvs(tmp_path / "data", n=400)
    offers = pd.concat([pd.read_csv(p) for p in data.glob("*.csv")])
    gold_ids = offers["id"].iloc[:30].tolist()
    checked = tmp_path / "labels_checked.csv"
    pd.DataFrame({"id": gold_ids, "label": ["rh"] * 29 + [None], "weak_label": [None] * 30}).to_csv(checked, index=False)

    train, gold = gold_split(offers, checked)
    assert not set(train["id"]) & set(gold["id"])
    assert len(gold) == 29  # the "unsure" answer is left out

    out = run(["baseline_keywords", "logreg"], checked_path=checked, data=str(data / "*.csv"),
              reports_dir=tmp_path / "reports")
    assert out["best"] == "logreg" and "site_category" in out["results"]
    saved = json.loads((tmp_path / "reports" / "gold_eval.json").read_text())
    assert saved["n_gold"] == 29


def test_error_analysis_helpers(tmp_path):
    from src.ml.evaluate import plot_confusion, top_confusions

    y = ["rh", "rh", "elec_meca", "elec_meca", "industrie_production"]
    p = ["rh", "elec_meca", "industrie_production", "industrie_production", "industrie_production"]
    top = top_confusions(y, p)
    assert top.iloc[0].tolist()[:3] == ["elec_meca", "industrie_production", 2]
    assert top.iloc[0]["share_of_true_class"] == 1.0
    plot_confusion(y, p, ["rh", "elec_meca", "industrie_production"], "t", tmp_path / "f" / "cm.png")
    assert (tmp_path / "f" / "cm.png").stat().st_size > 0
