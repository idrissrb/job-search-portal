"""Evaluation on the hand-checked offers (#13). Owner: Person B (Idriss).

    python -m src.ml.evaluate                 # logreg, nb, rf + baselines
    python -m src.ml.evaluate --models logreg

The held-out test of src.ml.train scores the model against WEAK labels, which are ~37 % wrong on the
checked sample. Here the 200 hand-checked offers (data/processed/labels_checked.csv) are a "gold" test set:
each model is trained on all the other offers (weak labels only) and scored against the hand labels.
Also reports how good the weak labels themselves are on the same offers (the "site category" baseline).
Writes reports/gold_eval.json and reports/gold_eval.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score

from src.ml.labels import DISPLAY_NAMES
from src.ml.train import ROOT, load_offers, make_models, prepare

CHECKED = ROOT / "data" / "processed" / "labels_checked.csv"
REPORTS = ROOT / "reports"
DEFAULT_MODELS = ["baseline_majority", "baseline_keywords", "logreg", "nb", "rf"]


def gold_split(df: pd.DataFrame, checked_path: Path = CHECKED) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(train, gold): train = weak-labelled offers not checked by hand; gold = checked offers with a hand label."""
    df = df.reset_index(drop=True)
    checked = pd.read_csv(checked_path, dtype=str).dropna(subset=["label"]).set_index("id")
    data = prepare(df, manual_labels=None)  # weak labels only
    train = data[~data["id"].isin(checked.index)]
    # gold: every checked offer, even if it has no weak label (prepare would have dropped it)
    offers = df.drop_duplicates("id").set_index("id")
    gold = checked.join(offers[["source", "site_category", "title", "description"]], how="inner").reset_index()
    from src.ml.preprocess import build_text
    gold["text"] = [build_text(t, d) for t, d in zip(gold["title"], gold["description"])]
    return train.reset_index(drop=True), gold


def score(y_true, y_pred) -> dict:
    return {"macro_f1": round(f1_score(y_true, y_pred, average="macro", zero_division=0), 3),
            "accuracy": round(accuracy_score(y_true, y_pred), 3)}


def run(model_names: list[str] | None = None, checked_path: Path = CHECKED, data: str | None = None,
        reports_dir: Path = REPORTS) -> dict:
    train, gold = gold_split(load_offers(data), checked_path)
    print(f"Train {len(train)} (weak labels) / gold {len(gold)} (hand labels)")
    results, reports = {}, {}

    # the site category itself, as a classifier (offers without a weak label count as wrong)
    weak = gold["weak_label"].fillna("none")
    results["site_category"] = score(gold["label"], weak)

    models = make_models()
    for name in model_names or DEFAULT_MODELS:
        model = models[name].fit(train["text"], train["label"])
        pred = model.predict(gold["text"])
        results[name] = score(gold["label"], pred)
        reports[name] = classification_report(gold["label"], pred, zero_division=0, output_dict=True)
        print(f"  {name:18s} macro F1 {results[name]['macro_f1']:.3f}   accuracy {results[name]['accuracy']:.3f}")
    print(f"  {'site_category':18s} macro F1 {results['site_category']['macro_f1']:.3f}   "
          f"accuracy {results['site_category']['accuracy']:.3f}   (weak label as the prediction)")

    best = max((m for m in results if m in models and not m.startswith("baseline")),
               key=lambda m: results[m]["macro_f1"])
    print(f"\nBest on gold: {best}")
    rep = reports[best]
    print(pd.DataFrame({DISPLAY_NAMES.get(c, c): {"f1": round(v["f1-score"], 2), "support": int(v["support"])}
                        for c, v in rep.items() if isinstance(v, dict) and c in DISPLAY_NAMES}).T.to_string())

    reports_dir = Path(reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(results).T.rename_axis("model").to_csv(reports_dir / "gold_eval.csv")
    (reports_dir / "gold_eval.json").write_text(json.dumps(
        {"n_train": len(train), "n_gold": len(gold), "results": results, "best": best,
         "per_class": rep}, indent=2, ensure_ascii=False))
    return {"results": results, "best": best}


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--models", help="comma-separated, e.g. logreg,nb")
    ap.add_argument("--data", help="glob of CSVs (default: data/raw, then data/sample)")
    a = ap.parse_args()
    run(a.models.split(",") if a.models else None, data=a.data)
