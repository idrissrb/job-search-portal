"""Tests for src/ml/label_app.py (sampling + storage; the UI is checked by hand)."""
import pandas as pd

from src.ml.label_app import agreement, build_sample, load_checked, save_answer
from src.ml.labels import CLASSES
from tests.fake_offers import make_offers


def test_sample_covers_classes_and_unlabelled():
    df = make_offers(1500, seed=3)
    s = build_sample(df, n=200, per_class_min=10, n_unlabelled=10)
    assert len(s) == 200 and s["id"].is_unique
    counts = s["weak_label"].value_counts()
    assert set(counts.index) == set(CLASSES)          # every class present
    assert (counts >= 10).all()
    assert s["weak_label"].isna().sum() == 10          # offers without weak label included
    assert counts["elec_meca"] >= 15                   # confused classes get extra offers
    assert build_sample(df, n=200)["id"].tolist() == s["id"].tolist()  # deterministic


def test_save_answer_overwrites_and_agreement(tmp_path):
    path = tmp_path / "labels_checked.csv"
    save_answer("keejob:1", "rh", "rh", path)                       # correct
    save_answer("keejob:2", "info_telecom", "commercial_vente", path)  # fixed
    save_answer("keejob:3", None, "elec_meca", path)                 # unsure
    save_answer("keejob:4", "autre", None, path)                     # no weak label
    save_answer("keejob:2", "commercial_vente", "commercial_vente", path)  # changed my mind
    checked = load_checked(path)
    assert len(checked) == 4
    assert checked.set_index("id")["status"].to_dict() == {
        "keejob:1": "correct", "keejob:3": "unsure", "keejob:4": "fixed", "keejob:2": "correct"}
    a = agreement(checked)
    assert a["with_weak_label"] == 2 and a["correct"] == 2 and a["rate"] == 1.0


def test_checked_file_is_readable_by_train(tmp_path):
    from src.ml.train import prepare

    df = make_offers(300, seed=4)
    path = tmp_path / "labels_checked.csv"
    first = df.iloc[0]
    save_answer(first["id"], "rh", None, path)
    save_answer(df.iloc[1]["id"], None, None, path)  # unsure rows are ignored by train
    out = prepare(df, manual_labels=path)
    row = out[out["id"] == first["id"]]
    if len(row):
        assert row["label"].item() == "rh"
    assert pd.read_csv(path).shape[0] == 2
