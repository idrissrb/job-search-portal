# Job Search Portal — ML mini-project (RT4, 2026/2027)

Two-person student project. Subject 3 of `docs/Description des Mini-projets 2026_2027.pdf`.
The teacher requires the **CRISP-DM** methodology (business understanding → data understanding →
data preparation → modeling → evaluation → deployment). Every phase must be visible in the final report.

**Goal:** scrape job offers from Tunisian sites (Keejob, Farojob, Tanitjobs), classify each offer
into a job domain with ML, and display them on a searchable web portal that refreshes automatically.

## Team & roles — READ THIS FIRST

| Role | Person | Owns |
|---|---|---|
| **Person A — Scraping & Backend** | **Fares** | `src/scraping/`, `src/db.py`, `src/pipeline.py`, `src/app/`, the scheduler |
| **Person B — Machine Learning** | **Idriss** | `src/ml/`, `notebooks/`, `models/`, labels, evaluation |

### How to know who you are working with
1. Read `CLAUDE.local.md` at the repo root (git-ignored, personal to each machine). It states who the user is.
2. If it does not exist, **ask the user**: "Are you Fares (Person A) or Idriss (Person B)?" and then
   create `CLAUDE.local.md` for them from the matching block of `docs/CLAUDE.local.example.md`.

### Working rules for Claude
- Work primarily in **your user's** folders. Do not rewrite the teammate's code; if a change
  there is needed, explain it and suggest the user tells their teammate (or opens an issue / PR).
- **Never change the data contract** (`docs/DATA_CONTRACT.md`) silently. It is the interface
  between A and B. Any change must be agreed by both and noted in the file's changelog.
- Work on a branch (`a/<topic>` for Fares, `b/<topic>` for Idriss) and merge into `main` via PR.
- **No Claude attribution:** never add `Co-Authored-By: Claude` (or any Claude/AI line) to commit
  messages, and no "Generated with Claude Code" footer in PRs. Commits are authored by Fares or Idriss only.
- **Sync:** a SessionStart hook (`.claude/hooks/git-sync.sh`) fetches GitHub at startup, fast-forwards a
  clean `main`, and otherwise reports new commits. If it reports teammate commits, mention them to the user
  and, on a feature branch, offer to `git merge origin/main`. Commit + push work before ending a session.
- Keep `docs/PLAN.md` up to date (tick tasks when done).
- Scrape politely: 1–2 s delay between requests, a normal User-Agent, no parallel hammering.
- Do not commit scraped data dumps, `.env` files, the SQLite DB, or model files.

## Repo layout
```
docs/            plan, data contract, subject PDF, report material
data/raw/        raw scraper output (CSV) — git-ignored
data/processed/  cleaned + labelled datasets
models/          saved classifier (classifier.joblib) — git-ignored
notebooks/       EDA and modeling notebooks (Person B)
src/scraping/    one scraper per site + common helpers (Person A)
src/db.py        SQLite access (Person A)
src/ml/          preprocessing, labels, training, predict() (Person B)
src/app/         Streamlit portal (Person A)
src/pipeline.py  scrape → dedupe → classify → store (A calls B's predict())
```

## Interface between A and B (full version in docs/DATA_CONTRACT.md)
- A stores offers with the contract's columns in SQLite `data/jobs.db`, table `offers`,
  and exports raw CSVs in `data/raw/` that B uses for training.
- B provides `src/ml/predict.py::predict(title: str, description: str) -> tuple[str, float]`
  returning `(domain, confidence)`. Until the real model exists it returns `("Autre", 0.0)`,
  so A's pipeline runs end-to-end from day 1.

## Commands
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.pipeline           # scrape + classify + store
python -m src.ml.train           # train and save models/classifier.joblib
streamlit run src/app/app.py     # launch the portal
```
