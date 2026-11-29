# Data contract (interface between Person A and Person B)

Change this file only with both teammates' agreement, and add a line to the changelog.

## Table `offers` (SQLite, `data/jobs.db`)

| Column | Type | Filled by | Notes |
|---|---|---|---|
| `id` | TEXT PK | A | `f"{source}:{source_id}"` |
| `source` | TEXT | A | `keejob` / `farojob` / `tanitjobs` |
| `url` | TEXT | A | link to the original offer |
| `title` | TEXT | A | |
| `company` | TEXT | A | nullable |
| `location` | TEXT | A | city / governorate, nullable |
| `contract_type` | TEXT | A | CDI / CDD / SIVP / Stage / Freelance…, nullable |
| `salary` | TEXT | A | raw text, nullable |
| `site_category` | TEXT | A | category/sector **as shown on the site** (used by B for weak labels) |
| `description` | TEXT | A | full text, HTML stripped |
| `date_posted` | TEXT | A | ISO `YYYY-MM-DD` |
| `scraped_at` | TEXT | A | ISO datetime |
| `predicted_domain` | TEXT | B (via `predict`) | one of the classes below |
| `confidence` | REAL | B (via `predict`) | 0–1 |

Raw scraper exports in `data/raw/*.csv` use the same column names (minus the last two).

## Target classes (`predicted_domain`)
`Dev Web & Logiciel`, `Data & IA`, `Réseaux & Télécom`, `Finance & Comptabilité`, `Marketing & Communication`,
`Service Client`, `Commercial & Vente`, `Ressources Humaines`, `Ingénierie & Industrie`, `Autre`

## ML function
```python
# src/ml/predict.py
def predict(title: str, description: str) -> tuple[str, float]: ...
```

## Changelog
- 2026-11-29 — v1 created.
