"""Manual label check (#11) — small Streamlit app. Owner: Person B (Idriss).

    streamlit run src/ml/label_app.py

1. The first run picks ~200 offers (all 15 classes, more from the classes the model confuses, plus a few
   offers without a weak label) → data/processed/to_check.csv  (fixed, so the sample does not change).
2. For each offer: ✅ if the weak label is right, otherwise click the right domain (or "unsure").
3. Every answer is saved at once to data/processed/labels_checked.csv (id, label, weak_label, …) —
   you can stop and come back; src.ml.train uses these labels automatically.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:  # `streamlit run` puts src/ml on the path, not the repo root
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.ml.labels import CLASSES, DISPLAY_NAMES, weak_label  # noqa: E402
from src.ml.train import load_offers, mark_duplicates  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
TO_CHECK = PROCESSED / "to_check.csv"
CHECKED = PROCESSED / "labels_checked.csv"
CHECKED_COLUMNS = ["id", "label", "weak_label", "status", "checked_at"]
# status: "correct" (weak label confirmed) | "fixed" (other class chosen) | "unsure" (label left empty)

# Classes most confused by the first model (reports/test_metrics.json, 2026-11-29) get extra offers.
CONFUSED = {"industrie_production", "elec_meca", "commercial_vente", "service_client", "finance_compta"}


# ------------------------------------------------------------------------------------------------
# Sample + storage (pure functions, tested in tests/test_label_app.py)
# ------------------------------------------------------------------------------------------------
def build_sample(df: pd.DataFrame, n: int = 200, per_class_min: int = 10, n_unlabelled: int = 10,
                 seed: int = 42) -> pd.DataFrame:
    """Stratified sample: up to `per_class_min` offers per class, extra offers for the CONFUSED classes,
    the rest proportional to class size, plus `n_unlabelled` offers that have no weak label."""
    df = df.drop_duplicates("id")
    df = df[~mark_duplicates(df)].copy()
    df["weak_label"] = [weak_label(s, c) for s, c in zip(df["source"], df["site_category"])]
    labelled, unlabelled = df[df["weak_label"].notna()], df[df["weak_label"].isna()]

    picked = []
    for cls, grp in labelled.groupby("weak_label"):
        k = min(len(grp), per_class_min + (5 if cls in CONFUSED else 0))
        picked.append(grp.sample(k, random_state=seed))
    picked = pd.concat(picked)
    rest = n - n_unlabelled - len(picked)
    if rest > 0:
        pool = labelled.drop(picked.index)
        picked = pd.concat([picked, pool.sample(min(rest, len(pool)), random_state=seed)])
    if n_unlabelled and len(unlabelled):
        picked = pd.concat([picked, unlabelled.sample(min(n_unlabelled, len(unlabelled)), random_state=seed)])
    cols = ["id", "source", "url", "title", "company", "site_category", "description", "weak_label"]
    return picked.sample(frac=1, random_state=seed)[cols].reset_index(drop=True)  # shuffled


def load_or_create_sample(path: Path = TO_CHECK, **kw) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path, dtype=str)
    sample = build_sample(load_offers(), **kw)
    path.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(path, index=False)
    return sample


def load_checked(path: Path = CHECKED) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path, dtype=str)
    return pd.DataFrame(columns=CHECKED_COLUMNS)


def save_answer(offer_id: str, label: str | None, weak: str | None, path: Path = CHECKED) -> pd.DataFrame:
    """Write (or overwrite) the answer for one offer. label=None means "unsure"."""
    weak = weak if isinstance(weak, str) else None
    status = "unsure" if label is None else ("correct" if label == weak else "fixed")
    checked = load_checked(path)
    checked = checked[checked["id"] != offer_id]
    row = {"id": offer_id, "label": label, "weak_label": weak, "status": status,
           "checked_at": datetime.now().isoformat(timespec="seconds")}
    checked = pd.concat([checked, pd.DataFrame([row])], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    checked.to_csv(path, index=False)
    return checked


def agreement(checked: pd.DataFrame) -> dict:
    """Share of weak labels confirmed, among answered offers that had a weak label (unsure excluded)."""
    sure = checked[(checked["status"] != "unsure") & checked["weak_label"].notna()]
    return {"answered": len(checked), "with_weak_label": len(sure),
            "correct": int((sure["status"] == "correct").sum()),
            "rate": float((sure["status"] == "correct").mean()) if len(sure) else None}


# ------------------------------------------------------------------------------------------------
# UI
# ------------------------------------------------------------------------------------------------
def app() -> None:
    import streamlit as st

    st.set_page_config(page_title="Label check", page_icon="🏷️", layout="wide")
    sample = load_or_create_sample()
    checked = load_checked()
    done = set(checked["id"])
    todo = [i for i in sample["id"] if i not in done]

    if "current" not in st.session_state or st.session_state.current in done:
        st.session_state.current = todo[0] if todo else None

    # ---- sidebar: progress + agreement ----
    a = agreement(checked)
    st.sidebar.title("🏷️ Label check (#11)")
    st.sidebar.progress(len(done & set(sample["id"])) / len(sample),
                        text=f"{len(done & set(sample['id']))} / {len(sample)} offers")
    if a["rate"] is not None:
        st.sidebar.metric("Weak labels confirmed", f"{a['rate']:.0%}", help=f"{a['correct']} / {a['with_weak_label']}")
    if len(checked):
        st.sidebar.caption("Last answers")
        last = checked.tail(5).iloc[::-1]
        for _, r in last.iterrows():
            title = sample.loc[sample["id"] == r["id"], "title"]
            name = DISPLAY_NAMES.get(r["label"], "unsure") if isinstance(r["label"], str) else "unsure"
            if st.sidebar.button(f"↩ {str(title.iloc[0] if len(title) else r['id'])[:35]} → {name}",
                                 key=f"redo-{r['id']}"):
                st.session_state.current = r["id"]  # re-open it to change the answer
                st.rerun()

    if st.session_state.current is None:
        st.success(f"All {len(sample)} offers checked 🎉  — weak labels confirmed: "
                   f"{a['rate']:.0%} ({a['correct']} / {a['with_weak_label']}).")
        st.write("Next: `python -m src.ml.train` uses `data/processed/labels_checked.csv` automatically.")
        return

    offer = sample[sample["id"] == st.session_state.current].iloc[0]
    weak = offer["weak_label"] if isinstance(offer["weak_label"], str) else None

    # ---- offer ----
    st.caption(f"{offer['source']} · {offer['id']} · [open on the site]({offer['url']})")
    st.header(offer["title"] if isinstance(offer["title"], str) else "(no title)")
    if isinstance(offer["company"], str):
        st.write(f"**{offer['company']}**")
    st.write(f"Site category: `{offer['site_category']}`")
    with st.container(height=320):
        st.text(offer["description"] if isinstance(offer["description"], str) else "(no description)")

    # ---- answer ----
    st.subheader("Domain")
    if weak:
        if st.button(f"✅  Correct: {DISPLAY_NAMES[weak]}", type="primary", use_container_width=True):
            save_answer(offer["id"], weak, weak)
            st.rerun()
        st.caption("…or pick the right domain:")
    else:
        st.info("No weak label (site category too vague or unknown) — pick the domain.")
    cols = st.columns(3)
    for k, code in enumerate(CLASSES):
        if code == weak:
            continue
        if cols[k % 3].button(DISPLAY_NAMES[code], key=f"cls-{code}", use_container_width=True):
            save_answer(offer["id"], code, weak)
            st.rerun()
    if st.button("🤷  Unsure / not a job offer — skip", use_container_width=True):
        save_answer(offer["id"], None, weak)
        st.rerun()


if __name__ == "__main__":
    app()
