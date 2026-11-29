# Job Search Portal — ML mini-project (RT4, 2026/2027)

Two-person student project. Subject 3 of `docs/Description des Mini-projets 2026_2027.pdf`.
The teacher requires the **CRISP-DM** methodology (business understanding → data understanding →
data preparation → modeling → evaluation → deployment). Every phase must be visible in the final report.

**Goal:** scrape job offers from Tunisian sites (Keejob, Farojob, Tanitjobs), classify each offer
into a job domain with ML, and display them on a searchable web portal that refreshes automatically.

## Team & roles — READ THIS FIRST

| Role | Person | Owns |
|---|---|---|
| **Person A — Scraping & Backend** | **Fares** | `src/scraping/`, `src/db.py`, `src/pipeline.py`, `src/scheduler.py`, `src/app/` (API), `frontend/` (portal) |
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
- **End of every task — push + PR + merge rule** (so both of us always have the same `main`):
  1. At the end of each task: commit, **push the branch**, open a PR (`Closes #<issue>`), tick the task in `docs/PLAN.md`.
  2. **Merge it right away** (no review needed) if the PR only touches **your own** files: your folders (see the
     roles table), `docs/report/`, your ticks in `docs/PLAN.md`, and items you add to the teammate's mailbox.
  3. **Wait for the teammate's review** before merging if the PR touches **shared** files — `docs/DATA_CONTRACT.md`,
     `CLAUDE.md`, `.claude/`, `requirements*.txt`/`requirements.in`, `README.md` — or the teammate's folders.
     Send a handoff item asking for the review.
  4. Before merging, check the PR has no conflict with `main`; after merging, switch back to an up-to-date `main`.
     The SessionStart hook then pulls `main` automatically for the teammate.
- **No Claude attribution:** never add `Co-Authored-By: Claude` (or any Claude/AI line) to commit
  messages, and no "Generated with Claude Code" footer in PRs. Commits are authored by Fares or Idriss only.
- **Sync:** a SessionStart hook (`.claude/hooks/git-sync.sh`) fetches GitHub at startup, fast-forwards a
  clean `main`, and otherwise reports new commits. If it reports teammate commits, mention them to the user
  and, on a feature branch, offer to `git merge origin/main`. Commit + push work before ending a session.
- **Handoff:** every point one teammate must tell the other goes in the repo, never only in chat — see
  "Handoff between A and B" below.
- Keep `docs/PLAN.md` up to date (tick tasks when done).
- Scrape politely: 1–2 s delay between requests, a normal User-Agent, no parallel hammering.
- Do not commit scraped data dumps, `.env` files, the SQLite DB, or model files.

## Handoff between A and B
Two mailboxes, committed in the repo:
- `docs/handoff/to-idriss.md` — written by Fares's side, items `F1, F2, …`
- `docs/handoff/to-fares.md` — written by Idriss's side, items `I1, I2, …`

**Sending.** Whenever something needs to be told to the teammate (a change they must make in their
folders, a decision, a question, a contract change), Claude does not just say "tell Idriss/Fares":
1. Append an item to the teammate's mailbox with the next number:
   `- [ ] **F5** YYYY-MM-DD — what to do, and why` (extra lines indented by 2 spaces).
2. Commit it with the related work and **push the branch** — the item reaches the teammate as soon
   as the branch is pushed, no need to wait for the PR merge.
3. Tell the user the item was added.

**Receiving.** The SessionStart hook lists the open items of your mailbox (from your working copy,
`origin/main` and the teammate's pushed branches). Tell the user about them at the start of the session.
When an item is handled, change `[ ]` to `[x]` and append `→ done YYYY-MM-DD: short note`, then commit + push.
Never delete or renumber items. Questions are answered by an item in the other mailbox.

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
src/app/         FastAPI: JSON API on data/jobs.db + serves the built portal (Person A)
src/pipeline.py  scrape → dedupe → classify → store (A calls B's predict())
src/scheduler.py runs the pipeline automatically (Person A)
frontend/        portal: React + Vite + TypeScript + Tailwind CSS (Person A)
```

## Interface between A and B (full version in docs/DATA_CONTRACT.md)
- A stores offers with the contract's columns in SQLite `data/jobs.db`, table `offers`,
  and exports raw CSVs in `data/raw/` that B uses for training.
- B provides `src/ml/predict.py::predict(title: str, description: str) -> tuple[str, float]`
  returning `(domain_code, confidence)`. Until the real model exists it returns `("autre", 0.0)`,
  so A's pipeline runs end-to-end from day 1.

## Same environment for both
Fares and Idriss must have **exactly the same environment**:
- **Python 3.12** (`.python-version`). Create the venv with it: `py -3.12 -m venv .venv` (Windows)
  or `python3.12 -m venv .venv` (macOS/Linux).
- **Exact library versions** pinned in `requirements.txt` (full `pip freeze`). `requirements.in` lists only
  the direct dependencies. Always install with `pip install -r requirements.txt`, never a bare `pip install x`.
- **Adding or upgrading a library:** add it to `requirements.in`, install, regenerate `requirements.txt`
  (`pip freeze`, keep the header and the `sys_platform == "win32"` markers), commit both files, and send a
  handoff item telling the teammate to run `pip install -r requirements.txt`.
- **Node.js** (portal only, `frontend/`): version in `frontend/.nvmrc`, exact packages in `frontend/package-lock.json`.
  Install with `npm ci` (never a bare `npm install x`); adding a package = commit `package.json` + `package-lock.json`.
  Only needed to work on the portal; the server builds it in Docker.
- Shared Claude Code config is in the repo (`CLAUDE.md`, `.claude/settings.json`, `.claude/hooks/`); never put
  project rules in personal settings. Only `CLAUDE.local.md` (who you are) differs between the two machines.

## Commands
```bash
py -3.12 -m venv .venv              # macOS/Linux: python3.12 -m venv .venv
.venv\Scripts\activate              # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest                           # run the tests
python -m src.pipeline           # scrape + classify + store
python -m src.ml.train           # train and save models/classifier.joblib
python -m src.scheduler          # auto-refresh (full run 03:00, runs at 09/15/21)
uvicorn src.app.api:app          # portal API (+ built portal) on http://127.0.0.1:8000
cd frontend && npm ci && npm run dev   # portal in dev mode (calls the API above)
```
