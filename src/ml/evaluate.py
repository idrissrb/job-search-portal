"""Evaluation on the hand-checked offers (#13). Owner: Person B (Idriss).

    python -m src.ml.evaluate                 # logreg, nb, rf + baselines
    python -m src.ml.evaluate --models logreg

The held-out test of src.ml.train scores the model against WEAK labels, which are ~37 % wrong on the
checked sample. Here the 200 hand-checked offers (data/processed/labels_checked.csv) are a "gold" test set:
each model is trained on all the other offers (weak labels only) and scored against the hand labels.
Also reports how good the weak labels themselves are on the same offers (the "site category" baseline).
Writes reports/gold_eval.json and reports/gold_eval.csv.

    python -m src.ml.evaluate --analyse       # error analysis of logreg (confusion matrices, errors, top words)

writes reports/figures/confusion_test.png (weak-label test set, same split as src.ml.train),
reports/figures/confusion_gold.png, reports/top_confusions.csv, reports/gold_errors.csv, reports/top_terms.csv.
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


# ------------------------------------------------------------------------------------------------
# Error analysis
# ------------------------------------------------------------------------------------------------
def plot_confusion(y_true, y_pred, labels: list[str], title: str, path: Path) -> None:
    """Row-normalised confusion matrix (each row = 100 % of the offers of that true class)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.metrics import confusion_matrix

    cm = confusion_matrix(y_true, y_pred, labels=labels, normalize="true")
    names = [DISPLAY_NAMES.get(c, c) for c in labels]
    fig, ax = plt.subplots(figsize=(11, 9))
    im = ax.imshow(cm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(labels)), names, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(labels)), names, fontsize=8)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j] >= 0.01:
                ax.text(j, i, f"{cm[i, j]:.0%}", ha="center", va="center", fontsize=7,
                        color="white" if cm[i, j] > 0.5 else "black")
    ax.set_xlabel("Predicted domain")
    ax.set_ylabel("True domain")
    ax.set_title(title)
    fig.colorbar(im, ax=ax, fraction=0.04)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def top_confusions(y_true, y_pred, n: int = 10) -> pd.DataFrame:
    df = pd.DataFrame({"true": list(y_true), "pred": list(y_pred)})
    err = df[df["true"] != df["pred"]].value_counts().rename("count").reset_index()
    per_class = df["true"].value_counts()
    err["share_of_true_class"] = (err["count"] / err["true"].map(per_class)).round(3)
    return err.head(n)


def top_terms(model, n: int = 12) -> pd.DataFrame:
    """Words with the largest LogReg weight for each class: what the model learned."""
    vec, clf = model.named_steps["tfidf"], model.named_steps["clf"]
    vocab = vec.get_feature_names_out()
    rows = [{"class": c, "top_terms": ", ".join(vocab[i] for i in clf.coef_[k].argsort()[::-1][:n])}
            for k, c in enumerate(clf.classes_)]
    return pd.DataFrame(rows)


def analyse(model_name: str = "logreg", checked_path: Path = CHECKED, data: str | None = None,
            reports_dir: Path = REPORTS, test_size: float = 0.2) -> dict:
    from sklearn.model_selection import train_test_split

    from src.ml.train import RANDOM_STATE

    reports_dir = Path(reports_dir)
    figures = reports_dir / "figures"
    df = load_offers(data)

    # 1) weak-label test set, same split as src.ml.train (manual labels included, like the final model)
    full = prepare(df)
    X_tr, X_te, y_tr, y_te = train_test_split(full["text"], full["label"], test_size=test_size,
                                              stratify=full["label"], random_state=RANDOM_STATE)
    model = make_models()[model_name].fit(X_tr, y_tr)
    pred_te = model.predict(X_te)
    labels = list(model.classes_)
    plot_confusion(y_te, pred_te, labels, f"{model_name}: test set ({len(y_te)} offers, site labels)",
                   figures / "confusion_test.png")
    conf_test = top_confusions(y_te, pred_te)

    # 2) gold set: model trained without the checked offers
    train, gold = gold_split(df, checked_path)
    gmodel = make_models()[model_name].fit(train["text"], train["label"])
    proba = gmodel.predict_proba(gold["text"])
    gold["pred"] = gmodel.classes_[proba.argmax(1)]
    gold["confidence"] = proba.max(1).round(3)
    plot_confusion(gold["label"], gold["pred"], labels, f"{model_name}: hand-checked offers ({len(gold)})",
                   figures / "confusion_gold.png")
    errors = gold[gold["label"] != gold["pred"]][
        ["id", "title", "label", "pred", "confidence", "weak_label", "site_category"]].sort_values("label")
    # an "error" where the model agrees with the site label = the site label was wrong, the model learnt it
    errors["model_followed_site_label"] = errors["pred"] == errors["weak_label"]

    terms = top_terms(gmodel)
    conf_test.to_csv(reports_dir / "top_confusions.csv", index=False)
    errors.to_csv(reports_dir / "gold_errors.csv", index=False)
    terms.to_csv(reports_dir / "top_terms.csv", index=False)

    print("\nTop confusions on the test set (true → predicted):")
    print(conf_test.to_string(index=False))
    print(f"\nGold errors: {len(errors)} / {len(gold)} — model followed the (wrong) site label in "
          f"{int(errors['model_followed_site_label'].sum())}; low confidence (< 0.4) in "
          f"{int((errors['confidence'] < 0.4).sum())}")
    print(f"Figures in {figures}")
    return {"top_confusions": conf_test, "errors": errors, "top_terms": terms}


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--models", help="comma-separated, e.g. logreg,nb")
    ap.add_argument("--data", help="glob of CSVs (default: data/raw, then data/sample)")
    ap.add_argument("--analyse", action="store_true", help="error analysis of logreg instead of the comparison")
    a = ap.parse_args()
    if a.analyse:
        analyse(data=a.data)
    else:
        run(a.models.split(",") if a.models else None, data=a.data)
