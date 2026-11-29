# Job Search Portal 🇹🇳

ML mini-project (RT4, 2026/2027): scrape Tunisian job offers (Keejob, Farojob, Tanitjobs),
classify them by job domain (TF-IDF + classic ML, CamemBERT bonus), and browse them on a portal.

- **Person A — Fares:** scraping, database, pipeline, scheduler, portal (FastAPI + React)
- **Person B — Idriss:** labels, preprocessing, models, evaluation

See `docs/PLAN.md` for tasks and `docs/DATA_CONTRACT.md` for the shared data format.

## Setup
```bash
git clone <repo-url> && cd job-search-portal
py -3.12 -m venv .venv            # macOS/Linux: python3.12 -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt   # exact pinned versions, same for both of us
cp docs/CLAUDE.local.example.md CLAUDE.local.md   # then keep only your block
```

## Run
```bash
python -m src.pipeline          # scrape → classify → store in data/jobs.db
python -m src.ml.train          # train the classifier
python -m src.scheduler         # auto-refresh every 6 h
uvicorn src.app.api:app         # portal API on http://127.0.0.1:8000
cd frontend && npm ci && npm run dev   # portal (React + Vite + TypeScript + Tailwind CSS)
```
