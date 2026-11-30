# Plan (~3 weeks)

## Week 1
- [x] **Both** — agree on `docs/DATA_CONTRACT.md` (day 1)
- [x] **A** — Keejob scraper → `data/raw/keejob.csv`
- [x] **A** — Farojob scraper → `data/raw/farojob.csv`
- [x] **A** — SQLite `src/db.py` (create table, upsert offers)
- [x] **B** — Business understanding section (CRISP-DM 1)
- [x] **B** — Final list of classes + mapping `site_category → class` (`src/ml/labels.py`)
- [x] **B** — Text cleaning (`src/ml/preprocess.py`) on the first sample

## Week 2
- [x] **A** — Tanitjobs scraper (Selenium not needed)
- [x] **A** — Cross-site deduplication + scheduler (auto-refresh every few hours)
- [x] **B** — Manual check of ~200 labels
- [x] **B** — EDA notebook (offers per class/site/city, text length…)
- [x] **B** — Train & compare TF-IDF + LogReg / Naive Bayes / RF / XGBoost
- [x] **B** — Evaluation: macro F1, confusion matrix, error analysis

## Week 3
- [x] **A** — Portal (FastAPI API + React/Vite/TypeScript/Tailwind): search, filters (domain, city, contract,
  source, date, experience, education, work mode, salary shown), stats, links
- [x] **B** — Save best model to `models/classifier.joblib`, real `predict()`
- [ ] **B** — (bonus) CamemBERT fine-tuning on Colab
- [ ] **Both** — CRISP-DM report, slides, demo rehearsal
