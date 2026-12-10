<div align="center">

# jobsearch 🇹🇳

**Every Tunisian job offer in one place, sorted by domain with machine learning.**

Scrapes Keejob, Farojob and Tanitjobs · classifies each offer into 15 job domains · refreshes itself four times a day

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF%20%2B%20LogReg-F7931E?logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-4-06B6D4?logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-offers-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-deployed-2496ED?logo=docker&logoColor=white)

[**Live portal**](https://jobsearch.tail09ac93.ts.net) · [Report (CRISP-DM)](docs/report/) · [Data contract](docs/DATA_CONTRACT.md)

<img src="docs/presentation/img/portal-offres.png" alt="The jobsearch portal: search bar, filters and offer cards coloured by domain" width="900">

</div>

## Why

Job offers in Tunisia are spread across several sites, each with its own categories, and those categories are
often wrong: on 200 offers we checked by hand, **the sites' own category was right only ~60 % of the time**.
jobsearch collects the offers from all three sites, gives each one a domain with a single classifier, removes
duplicates and shows everything in one searchable portal.

## Highlights

- **~3,800 live offers** from 3 sites, plus an archive of 4,500+ older offers used for training.
- **The model beats the labels it learned from**: macro F1 **0.79** on 200 hand-checked offers, against **0.58**
  for the sites' own categories (weak supervision: the sites' errors are scattered, the good examples agree).
- **Fully automatic**: a full scrape every night, quick refreshes at 09:00, 15:00 and 21:00 (Tunis time),
  nightly backups, code updates with automatic rollback, and a new model is tested and installed on its own.
- **Polite scraping**: robots.txt respected, 1.5 s between requests, never two requests at once on a site.
- **Fast portal**: accent-insensitive search ("ingenieur" finds "Ingénieur") answers in a few milliseconds,
  with faceted filters (domain, governorate, experience, contract, work mode…) and a statistics page.

## How it works

```mermaid
flowchart LR
    subgraph Sources
        K[Keejob]
        F[Farojob]
        T[Tanitjobs]
    end
    K & F & T -->|3 polite scrapers| P[Pipeline]
    P -->|predict_top2| M[(TF-IDF +<br/>Logistic Regression)]
    P -->|upsert + dedupe| DB[(SQLite<br/>offers)]
    P -->|raw CSV| TR[Training<br/>CRISP-DM]
    TR -->|classifier.joblib| M
    DB --> API[FastAPI]
    API --> UI[React portal]
    S[Scheduler<br/>03:00 · 09 · 15 · 21] --> P
```

| Step | What happens |
|---|---|
| **Scrape** | One scraper per site: Keejob (`llms-full.txt` + Markdown pages), Tanitjobs (JSON-LD `JobPosting`, no Selenium), Farojob (listing + offer pages). Rows are written one at a time, so a crash loses at most one offer. |
| **Classify** | Each new or changed offer gets a main domain and, when the model hesitates, a second one. When a new model ships, every offer is re-classified without re-scraping. |
| **Deduplicate** | Same company, same cleaned title, same governorate, published within 30 days → shown once, with "also on…". |
| **Serve** | FastAPI keeps the visible offers in memory (read-only DB, reloaded when the pipeline writes) and serves the built React site. |

## Machine learning

Trained on ~8,000 offers labelled with **weak labels** (the sites' categories mapped to 15 shared domains),
evaluated on **200 offers labelled by hand** that no model ever saw.

| Classifier | Macro F1 (hand-checked) | Accuracy |
|---|---|---|
| Majority class | 0.006 | 0.050 |
| Site category (no ML) | 0.584 | 0.595 |
| Keyword rules | 0.650 | 0.655 |
| XGBoost | 0.714 | 0.735 |
| Random Forest | 0.725 | 0.745 |
| Naive Bayes | 0.753 | 0.760 |
| **Logistic Regression** | **0.787** | **0.790** |

Full method, error analysis and confusion matrices: [phase 4](docs/report/04_modeling.md) and
[phase 5](docs/report/05_evaluation.md) of the report.

<details>
<summary><b>The 15 domains</b></summary>

Informatique & Télécom · Commercial & Vente · Industrie, Production & Qualité · Électricité, Électronique &
Mécanique · Finance, Comptabilité & Banque · Marketing, Communication & Design · Administration & Secrétariat ·
Service Client & Call Center · Logistique & Transport · BTP, Architecture & Immobilier · Ressources Humaines ·
Santé & Pharmacie · Enseignement & Formation · Hôtellerie, Tourisme & Restauration · Autre

</details>

## Quick start

Requires **Python 3.12** (and Node.js, only to work on the portal).

```bash
git clone https://github.com/idrissrb/job-search-portal.git && cd job-search-portal
py -3.12 -m venv .venv                 # macOS/Linux: python3.12 -m venv .venv
.venv\Scripts\activate                 # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt        # exact pinned versions

python -m src.pipeline                 # scrape → classify → store in data/jobs.db
python -m src.ml.train                 # train models/classifier.joblib
uvicorn src.app.api:app                # API + built portal on http://127.0.0.1:8000
cd frontend && npm ci && npm run dev   # portal in dev mode
python -m src.scheduler                # automatic refresh
pytest                                 # tests (no network needed)
```

Production runs in Docker Compose on a home server (one image: Node builds the site, Python serves it):
see [`deploy/README.md`](deploy/README.md).

## Project structure

```
src/scraping/    one scraper per site + shared polite HTTP session
src/pipeline.py  scrape → classify → dedupe → store
src/scheduler.py nightly full run + daytime quick runs
src/db.py        SQLite access (table offers)
src/ml/          preprocessing, weak labels, training, evaluation, predict()
src/app/         FastAPI API (search, facets, stats)
frontend/        React + Vite + TypeScript + Tailwind CSS portal
notebooks/       exploratory analysis
reports/         metrics and figures of the evaluation
deploy/          Dockerfile, Compose, cron, model sync
docs/report/     the six CRISP-DM phases
tests/           pytest suite
```

## Methodology

Built following **CRISP-DM**, each phase documented in [`docs/report/`](docs/report/):
[business understanding](docs/report/01_business_understanding.md) ·
[data understanding](docs/report/02_data_understanding.md) ·
[data preparation](docs/report/03_data_preparation.md) ·
[modeling](docs/report/04_modeling.md) ·
[evaluation](docs/report/05_evaluation.md) ·
[deployment](docs/report/06_deployment.md).

## Team

Machine learning mini-project, RT4, INSAT, 2026–2027.

| | Role |
|---|---|
| [**Fares Jebali**](https://github.com/faressjebali) | Scraping, database, pipeline, scheduler, API, portal, deployment |
| [**Idriss**](https://github.com/idrissrb) | Labels, preprocessing, models, evaluation |

The interface between both halves is fixed in [`docs/DATA_CONTRACT.md`](docs/DATA_CONTRACT.md); contributor
setup and working rules are in [`CLAUDE.md`](CLAUDE.md) and [`docs/PLAN.md`](docs/PLAN.md).
