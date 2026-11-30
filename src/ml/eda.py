"""Exploratory data analysis (#12, CRISP-DM "data understanding"). Owner: Person B (Idriss).

    python -m src.ml.eda            # reads data/raw/*.csv (else data/sample/*.csv)

Writes, for the report and the slides:
  reports/figures/eda_domains.png        offers per domain (weak label), stacked by site
  reports/figures/eda_over_time.png      offers per year of publication and site (date_posted)
  reports/figures/eda_text_length.png    description length in words, per site
  reports/figures/eda_governorates.png   offers per governorate
  reports/eda_missing.csv                % of empty values per column and site
  reports/eda_summary.json               key numbers (offers, duplicates, languages, label quality…)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from src.ml.labels import CLASSES, DISPLAY_NAMES, weak_label
from src.ml.train import ROOT, load_offers, mark_duplicates

REPORTS = ROOT / "reports"
CHECKED = ROOT / "data" / "processed" / "labels_checked.csv"

# Chart style: one categorical hue per site, in a fixed order (validated palette, light surface).
SITES = ["keejob", "farojob", "tanitjobs"]
SITE_COLORS = {"keejob": "#257de0", "farojob": "#f47230", "tanitjobs": "#00b894"}
SINGLE = "#257de0"
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e7e7e7"
ARABIC = re.compile(r"[؀-ۿ]")


def _style(ax, title: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(title, color=TEXT, loc="left", fontsize=12, pad=12)
    ax.set_xlabel(xlabel, color=TEXT_2)
    ax.set_ylabel(ylabel, color=TEXT_2)
    ax.tick_params(colors=TEXT_2, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_axisbelow(True)


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor="white")


def load(data: str | None = None) -> pd.DataFrame:
    df = load_offers(data).drop_duplicates("id").reset_index(drop=True)
    df["is_duplicate"] = mark_duplicates(df).to_numpy()
    df["weak_label"] = [weak_label(s, c, t) for s, c, t in zip(df["source"], df["site_category"], df["title"])]
    desc = df["description"].fillna("")
    df["desc_words"] = desc.str.split().str.len()
    df["has_arabic"] = (df["title"].fillna("") + " " + desc).str.contains(ARABIC)
    df["month"] = pd.to_datetime(df["date_posted"], errors="coerce").dt.to_period("M")
    return df


def summary(df: pd.DataFrame, checked_path: Path = CHECKED) -> dict:
    out = {
        "offers": len(df),
        "offers_per_site": df["source"].value_counts().to_dict(),
        "cross_site_duplicates": int(df["is_duplicate"].sum()),
        "with_weak_label_pct": round(100 * df["weak_label"].notna().mean(), 1),
        "with_weak_label_pct_per_site": (100 * df.groupby("source")["weak_label"].apply(
            lambda x: x.notna().mean())).round(1).to_dict(),
        "with_arabic_pct": round(100 * df["has_arabic"].mean(), 1),
        "empty_description_pct": round(100 * (df["desc_words"] == 0).mean(), 1),
        "median_description_words": int(df.loc[df["desc_words"] > 0, "desc_words"].median()),
        "tunis_grand_tunis_pct": (round(100 * df["governorate"].isin(
            ["Tunis", "Ariana", "Ben Arous", "La Manouba"]).sum() / df["governorate"].notna().sum(), 1)
            if df["governorate"].notna().any() else None),
        "date_posted_range": [str(df["month"].min()), str(df["month"].max())],
        "domains": df["weak_label"].value_counts().to_dict(),
        "imbalance_ratio_largest_smallest": round(df["weak_label"].value_counts().max()
                                                  / df["weak_label"].value_counts().min(), 1),
    }
    if Path(checked_path).exists():
        c = pd.read_csv(checked_path, dtype=str)
        sure = c[(c["status"] != "unsure") & c["weak_label"].notna()]
        out["hand_checked"] = len(c)
        out["site_label_correct_pct"] = round(100 * (sure["status"] == "correct").mean(), 1)
    return out


def missing_table(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["title", "company", "location", "contract_type", "experience", "education_level", "salary",
            "site_category", "description", "date_posted"]
    cols = [c for c in cols if c in df.columns]
    empty = df[cols].isna() | df[cols].astype(str).apply(lambda s: s.str.strip() == "")
    return (100 * empty.groupby(df["source"]).mean()).round(1).T.reindex(columns=SITES).dropna(axis=1, how="all")


def plot_domains(df: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    labelled = df[df["weak_label"].notna()]
    table = pd.crosstab(labelled["weak_label"], labelled["source"]).reindex(columns=SITES, fill_value=0)
    table = table.reindex([c for c in CLASSES if c in table.index])
    table = table.loc[table.sum(axis=1).sort_values().index]  # largest at the top
    fig, ax = plt.subplots(figsize=(9, 6.5))
    left = pd.Series(0, index=table.index)
    for site in table.columns:
        ax.barh([DISPLAY_NAMES[c] for c in table.index], table[site], left=left, height=0.7,
                color=SITE_COLORS[site], edgecolor="white", linewidth=1, label=site.capitalize())
        left += table[site]
    for i, total in enumerate(left):
        ax.text(total + left.max() * 0.01, i, f"{total:,}".replace(",", " "), va="center", fontsize=8, color=TEXT_2)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.legend(frameon=False, loc="lower right")
    _style(ax, f"Offers per domain (site category → weak label), {len(labelled):,} offers".replace(",", " "),
           xlabel="offers")
    _save(fig, path)
    plt.close(fig)


def plot_over_time(df: pd.DataFrame, path: Path) -> None:
    """Offers per year of publication. Keejob/Tanitjobs only list offers online now; Farojob is an archive."""
    import matplotlib.pyplot as plt

    t = df.dropna(subset=["month"])
    table = pd.crosstab(t["month"].dt.year, t["source"]).reindex(columns=SITES, fill_value=0)
    table = table.loc[:, table.sum() > 0]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    bottom = pd.Series(0, index=table.index)
    for site in table.columns:
        ax.bar(table.index.astype(str), table[site], bottom=bottom, width=0.7, color=SITE_COLORS[site],
               edgecolor="white", linewidth=1, label=site.capitalize())
        bottom += table[site]
    for i, total in enumerate(bottom):
        ax.text(i, total + bottom.max() * 0.01, f"{total:,}".replace(",", " "), ha="center", fontsize=8, color=TEXT_2)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.legend(frameon=False, loc="upper left")
    _style(ax, "Offers per year of publication (Keejob, Tanitjobs: online now; Farojob: archive)", ylabel="offers")
    _save(fig, path)
    plt.close(fig)


def plot_text_length(df: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    sites = [s for s in SITES if (df["source"] == s).any()]
    fig, axes = plt.subplots(1, len(sites), figsize=(4 * len(sites), 3.6), sharey=False, squeeze=False)
    cap = int(df["desc_words"].quantile(0.98)) or 1
    for ax, site in zip(axes[0], sites):
        w = df.loc[(df["source"] == site) & (df["desc_words"] > 0), "desc_words"].clip(upper=cap)
        ax.hist(w, bins=30, color=SITE_COLORS[site], edgecolor="white", linewidth=0.5)
        med = int(w.median()) if len(w) else 0
        ax.axvline(med, color=TEXT, linewidth=1, linestyle="--")
        ax.text(med, ax.get_ylim()[1] * 0.92, f" median {med}", fontsize=8, color=TEXT)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        _style(ax, site.capitalize(), xlabel=f"words in the description (last bar: ≥ {cap})")
    axes[0][0].set_ylabel("offers", color=TEXT_2)
    fig.suptitle("Description length", x=0.01, ha="left", color=TEXT)
    _save(fig, path)
    plt.close(fig)


def plot_governorates(df: pd.DataFrame, path: Path, top: int = 12) -> None:
    """Offers per governorate (contract column; NULL when unknown or several)."""
    import matplotlib.pyplot as plt

    g = df["governorate"].dropna().value_counts()
    counts = pd.concat([g.head(top), pd.Series({"Other governorates": g.iloc[top:].sum()})])[::-1]
    known = 100 * df["governorate"].notna().mean()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(counts.index, counts.values, height=0.7, color=SINGLE)
    for i, v in enumerate(counts.values):
        ax.text(v + counts.max() * 0.01, i, f"{v:,}".replace(",", " "), va="center", fontsize=8, color=TEXT_2)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    _style(ax, f"Offers per governorate (known for {known:.0f} % of offers)", xlabel="offers")
    _save(fig, path)
    plt.close(fig)


def run(data: str | None = None, reports_dir: Path = REPORTS, checked_path: Path = CHECKED) -> dict:
    reports_dir = Path(reports_dir)
    figures = reports_dir / "figures"
    df = load(data)
    s = summary(df, checked_path)
    plot_domains(df, figures / "eda_domains.png")
    plot_over_time(df, figures / "eda_over_time.png")
    plot_text_length(df, figures / "eda_text_length.png")
    plot_governorates(df, figures / "eda_governorates.png")
    missing = missing_table(df)
    missing.to_csv(reports_dir / "eda_missing.csv")
    (reports_dir / "eda_summary.json").write_text(json.dumps(s, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in s.items() if k != "domains"}, indent=2, ensure_ascii=False))
    print("\n% empty values per column and site:\n" + missing.to_string())
    print(f"\nFigures in {figures}")
    return s


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="glob of CSVs (default: data/raw, then data/sample)")
    run(ap.parse_args().data)
