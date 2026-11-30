"""Train, compare and save the domain classifier. Owner: Person B (Idriss).  Issue #18.

CRISP-DM 3 → 5 in one command:
    data preparation  : load raw CSVs, weak labels from site_category (+ manual labels if any),
                        drop cross-site duplicates (contract rule) and unusable rows
    modeling          : TF-IDF + {Logistic Regression, Naive Bayes, Random Forest, XGBoost}
                        vs. baselines {most frequent class, keyword rules}, stratified k-fold CV
    evaluation        : best model by macro F1 (CV) → scored once on a held-out test set
    then              : refit the best model on all data → models/classifier.joblib
                        (its info — version, scores, class counts — is stored in the pipeline as `model_info_`)

Usage:
    python -m src.ml.train                          # data/raw/*.csv (falls back to data/sample/*.csv)
    python -m src.ml.train --data "data/sample/*.csv" --models logreg,nb --cv 3
    python -m src.ml.train --no-save                # compare only, don't overwrite the saved model

Every saved pipeline starts with preprocess.clean_texts, so predict() feeds it raw text.
"""
from __future__ import annotations

import argparse
import glob
import json
import time
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

from src.ml.baselines import KeywordClassifier, LabelEncodedXGB
from src.ml.labels import CLASSES, DISPLAY_NAMES, weak_label
from src.ml.preprocess import build_text, clean_texts

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
MANUAL_LABELS = ROOT / "data" / "processed" / "labels_checked.csv"  # columns: id, label  (issue #11)
RANDOM_STATE = 42
MIN_PER_CLASS = 5  # classes with fewer labelled offers can't be split/cross-validated reliably


# ------------------------------------------------------------------------------------------------
# Data preparation
# ------------------------------------------------------------------------------------------------
def load_offers(pattern: str | None = None) -> pd.DataFrame:
    """Read the raw scraper CSVs (data contract format). Default: data/raw/*.csv, else data/sample/*.csv."""
    patterns = [pattern] if pattern else [str(ROOT / "data/raw/*.csv"), str(ROOT / "data/sample/*.csv")]
    for p in patterns:
        files = sorted(glob.glob(p))
        if files:
            df = pd.concat([pd.read_csv(f, dtype=str) for f in files], ignore_index=True)
            print(f"Loaded {len(df)} offers from {len(files)} file(s): {', '.join(Path(f).name for f in files)}")
            return df
    raise FileNotFoundError(f"No CSV found for {patterns}. Ask Fares for a sample (handoff I6).")


def mark_duplicates(df: pd.DataFrame) -> pd.Series:
    """Contract rule "Cross-site duplicates" (v3.2), computed by A's own code: the rows are loaded into an
    in-memory SQLite table and `src.db.recompute_duplicates` marks the copies, so training, EDA and the portal
    always use the same rule (same company + title without "(H/F)" / " | <place>", dates <= 30 days apart,
    same governorate or one unknown; the first scraped is the original). Returns True for copies.
    A repeated `id` (same offer in two CSVs) is a copy too."""
    from src import db

    conn = db.connect(":memory:")
    first = ~df["id"].duplicated(keep="first")
    cols = ["id", "source", "url", "title", "company", "governorate", "date_posted", "scraped_at"]
    rows = df.loc[first].reindex(columns=cols).astype(object).where(lambda x: x.notna(), None)
    rows = rows.assign(source=rows["source"].fillna(""), url=rows["url"].fillna(""), title=rows["title"].fillna(""),
                       scraped_at=rows["scraped_at"].fillna(""))
    conn.executemany(
        "INSERT INTO offers (id, source, url, title, company, governorate, date_posted, scraped_at, last_seen_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(*r, r[-1]) for r in rows.itertuples(index=False, name=None)])
    db.recompute_duplicates(conn)
    copies = {r["id"] for r in conn.execute("SELECT id FROM offers WHERE duplicate_of IS NOT NULL")}
    conn.close()
    return (df["id"].isin(copies) & first) | ~first


def prepare(df: pd.DataFrame, manual_labels: Path | None = MANUAL_LABELS) -> pd.DataFrame:
    """Add `text` and `label`; drop duplicates, unlabelled and empty rows. Prints what was dropped."""
    n0 = len(df)
    df = df.drop_duplicates("id").copy()
    df = df[~mark_duplicates(df)]
    n_dedup = len(df)

    df["label"] = [weak_label(s, c, t) for s, c, t in zip(df["source"], df["site_category"], df["title"])]
    df["label_origin"] = np.where(df["label"].notna(), "weak", None)
    if manual_labels is not None and Path(manual_labels).exists():
        manual = pd.read_csv(manual_labels, dtype=str).dropna(subset=["label"]).set_index("id")["label"]
        bad = set(manual) - set(CLASSES)
        if bad:
            raise ValueError(f"Unknown class codes in {manual_labels}: {bad}")
        hit = df["id"].isin(manual.index)
        df.loc[hit, "label"] = df.loc[hit, "id"].map(manual)
        df.loc[hit, "label_origin"] = "manual"
        print(f"Manual labels applied: {hit.sum()}")

    df["text"] = [build_text(t, d) for t, d in zip(df["title"], df["description"])]
    df = df[df["label"].notna() & (df["text"].str.strip() != "")]

    counts = df["label"].value_counts()
    rare = counts[counts < MIN_PER_CLASS].index.tolist()
    if rare:
        print(f"⚠ Classes with < {MIN_PER_CLASS} offers left out of training: {rare}")
        df = df[~df["label"].isin(rare)]
    print(f"Offers: {n0} loaded → {n_dedup} after removing duplicates → {len(df)} labelled and usable")
    return df.reset_index(drop=True)


# ------------------------------------------------------------------------------------------------
# Models
# ------------------------------------------------------------------------------------------------
def tfidf() -> TfidfVectorizer:
    # words + word pairs ("chef chantier", "service client"); sublinear tf dampens repeated words
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True, max_features=50_000)


def make_models() -> dict[str, Pipeline]:
    clean = ("clean", FunctionTransformer(clean_texts))
    return {
        "baseline_majority": Pipeline([clean, ("clf", DummyClassifier(strategy="most_frequent"))]),
        "baseline_keywords": Pipeline([clean, ("clf", KeywordClassifier())]),
        "logreg": Pipeline([clean, ("tfidf", tfidf()),
                            ("clf", LogisticRegression(C=5, max_iter=2000, class_weight="balanced"))]),
        "nb": Pipeline([clean, ("tfidf", tfidf()), ("clf", ComplementNB(alpha=0.3))]),
        "rf": Pipeline([clean, ("tfidf", tfidf()),
                        ("clf", RandomForestClassifier(n_estimators=300, class_weight="balanced_subsample",
                                                       n_jobs=-1, random_state=RANDOM_STATE))]),
        "xgb": Pipeline([clean, ("tfidf", tfidf()), ("clf", LabelEncodedXGB(random_state=RANDOM_STATE))]),
    }


BASELINES = {"baseline_majority", "baseline_keywords"}


# ------------------------------------------------------------------------------------------------
# Train / compare / evaluate / save
# ------------------------------------------------------------------------------------------------
def compare(X, y, models: dict[str, Pipeline], cv: int) -> pd.DataFrame:
    """Stratified k-fold CV on the training set. Returns one row per model, sorted by macro F1."""
    folds = StratifiedKFold(n_splits=cv, shuffle=True, random_state=RANDOM_STATE)
    rows = []
    for name, model in models.items():
        t0 = time.perf_counter()
        scores = cross_validate(model, X, y, cv=folds, scoring=["f1_macro", "accuracy"], n_jobs=1)
        rows.append({"model": name, "f1_macro": scores["test_f1_macro"].mean(),
                     "f1_macro_std": scores["test_f1_macro"].std(),
                     "accuracy": scores["test_accuracy"].mean(), "seconds": time.perf_counter() - t0})
        print(f"  {name:<18} macro F1 {rows[-1]['f1_macro']:.3f} ± {rows[-1]['f1_macro_std']:.3f}"
              f"   accuracy {rows[-1]['accuracy']:.3f}   ({rows[-1]['seconds']:.1f}s)")
    return pd.DataFrame(rows).sort_values("f1_macro", ascending=False).reset_index(drop=True)


def run(data: str | None = None, model_names: list[str] | None = None, cv: int = 5, test_size: float = 0.2,
        save: bool = True, models_dir: Path = MODELS_DIR, reports_dir: Path = REPORTS_DIR,
        manual_labels: Path | None = MANUAL_LABELS) -> dict:
    df = prepare(load_offers(data), manual_labels=manual_labels)
    if df["label"].nunique() < 2:
        raise ValueError("Need at least 2 classes with enough labelled offers to train.")
    print("Class distribution:\n" + df["label"].value_counts().to_string())

    all_models = make_models()
    names = model_names or list(all_models)
    models = {n: all_models[n] for n in names}

    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["label"], test_size=test_size, stratify=df["label"], random_state=RANDOM_STATE)
    cv = max(2, min(cv, y_train.value_counts().min()))
    print(f"\nTrain {len(X_train)} / test {len(X_test)} — {cv}-fold stratified CV on train:")
    results = compare(X_train, y_train, models, cv)

    candidates = results[~results["model"].isin(BASELINES)]
    best_name = (candidates if len(candidates) else results).iloc[0]["model"]
    best = all_models[best_name].fit(X_train, y_train)
    y_pred = best.predict(X_test)
    labels_present = [c for c in CLASSES if c in set(y_train) | set(y_test)]
    test_metrics = {
        "f1_macro": float(f1_score(y_test, y_pred, average="macro")),
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "report": classification_report(y_test, y_pred, labels=labels_present, zero_division=0, output_dict=True),
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=labels_present).tolist(),
        "labels": labels_present,
    }
    print(f"\nBest model: {best_name} → held-out test: macro F1 {test_metrics['f1_macro']:.3f}, "
          f"accuracy {test_metrics['accuracy']:.3f}")
    print(classification_report(y_test, y_pred, labels=labels_present, zero_division=0,
                                target_names=[DISPLAY_NAMES[c] for c in labels_present]))

    version = f"tfidf-{best_name}-{datetime.now():%Y%m%d-%H%M}"
    info = {
        "model_version": version, "model": best_name, "trained_at": datetime.now().isoformat(timespec="seconds"),
        "n_offers": int(len(df)), "n_train": int(len(X_train)), "n_test": int(len(X_test)), "cv_folds": cv,
        "class_counts": df["label"].value_counts().to_dict(),
        "label_origin": df["label_origin"].value_counts().to_dict(),
        "cv_results": results.to_dict(orient="records"),
        "test": {k: test_metrics[k] for k in ("f1_macro", "accuracy")},
    }

    reports_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(reports_dir / "model_comparison.csv", index=False)
    (reports_dir / "test_metrics.json").write_text(json.dumps(test_metrics, indent=2, ensure_ascii=False))

    if save:
        final = all_models[best_name].fit(df["text"], df["label"])  # refit on ALL labelled data
        final.model_info_ = info  # read by predict.py (MODEL_VERSION); travels with the model file
        models_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(final, models_dir / "classifier.joblib")
        print(f"Saved {models_dir / 'classifier.joblib'}  (MODEL_VERSION = {version})")
    return {"results": results, "best": best_name, "test": test_metrics, "info": info}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help='glob of CSVs, e.g. "data/sample/*.csv" (default: data/raw, then data/sample)')
    ap.add_argument("--models", help="comma-separated subset of: " + ", ".join(make_models()))
    ap.add_argument("--cv", type=int, default=5)
    ap.add_argument("--test-size", type=float, default=0.2)
    ap.add_argument("--no-save", action="store_true", help="compare only; keep the current saved model")
    a = ap.parse_args()
    run(a.data, a.models.split(",") if a.models else None, a.cv, a.test_size, save=not a.no_save)


if __name__ == "__main__":
    main()
