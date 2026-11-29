# Data contract (interface between Person A and Person B)

Change this file only with both teammates' agreement, and add a line to the changelog.

## Table `offers` (SQLite, `data/jobs.db`)

| Column | Type | Filled by | Notes |
|---|---|---|---|
| `id` | TEXT PK | A | `f"{source}:{source_id}"` — see "Stable ids" below |
| `source` | TEXT | A | `keejob` / `farojob` / `tanitjobs` |
| `url` | TEXT | A | link to the original offer |
| `title` | TEXT | A | |
| `company` | TEXT | A | nullable |
| `location` | TEXT | A | raw location text as shown on the site, nullable |
| `governorate` | TEXT | A | normalized from `location`: one of the 24 governorates below, or `Étranger`; nullable when it can't be determined |
| `contract_type` | TEXT | A | one of the fixed values below, nullable |
| `experience` | TEXT | A | required experience as shown on the site (e.g. `3-5 ans`), nullable |
| `education_level` | TEXT | A | required education as shown on the site (e.g. `Bac + 5`), nullable |
| `salary` | TEXT | A | raw text, nullable |
| `site_category` | TEXT | A | category/sector **as shown on the site** (used by B for weak labels). If the site gives several, they are joined with `" \| "` in site order, e.g. `Informatique \| Télécom`. Nullable |
| `description` | TEXT | A | full text, see "Description text" below |
| `date_posted` | TEXT | A | ISO `YYYY-MM-DD`, **nullable**. Relative dates ("il y a 3 jours") are converted using the scrape date. Empty when the site shows no date — never filled with a guessed or scrape date |
| `scraped_at` | TEXT | A | ISO datetime of the **first** scrape that found the offer; never changes afterwards |
| `last_seen_at` | TEXT | A | ISO datetime of the **latest** scrape that found the offer (updated on every run) |
| `predicted_domain` | TEXT | B (via `predict`) | one of the classes below |
| `confidence` | REAL | B (via `predict`) | 0–1 |
| `model_version` | TEXT | B (via `MODEL_VERSION`) | which model produced `predicted_domain`; `none` while no model exists |

## Rules

### Missing values
A missing value is stored as **NULL** (empty cell in CSV). Never `""`, `"N/A"`, `"-"`, `"Non spécifié"`…
Site placeholders of that kind are converted to NULL by the scraper.

### Stable ids
`source_id` is the **site's own identifier** of the offer (usually the number or slug in its URL,
e.g. `keejob.com/offres-emploi/12345/...` → `12345`), never a row counter. The same offer must get the
same `id` on every scrape, because B's manual labels are keyed by `id`.

### Description text
HTML tags are removed, **line breaks are kept**, and the text stays as written (original case, language
and accents). All ML cleaning (lowercasing, stopwords, …) is done by B in `src/ml/preprocess.py`.

### Cross-site duplicates
The same offer can be published on several sites, with a different `id` on each.
- **Database (`offers`)**: one row per real offer. Two offers are duplicates when their normalized
  `title` + `company` + `date_posted` match (lowercase, accents and extra spaces removed). The first
  source scraped is kept; later copies are not inserted.
- **Raw CSVs**: keep every offer from every site, duplicates included, so B can dedupe (or not) for
  training as B prefers.

### Offers removed from the sites
An offer whose `last_seen_at` is older than **7 days** is considered expired: the portal hides it, but
it stays in the database (still usable for training).

### Re-classification
When a new model is saved, A's pipeline can re-run `predict()` on every row whose `model_version`
differs from the current `MODEL_VERSION`, without scraping again.

## Raw CSV exports (`data/raw/<source>.csv`)
- One file per site: `keejob.csv`, `farojob.csv`, `tanitjobs.csv`.
- Same columns as the `offers` table, minus `predicted_domain`, `confidence` and `model_version`.
- **UTF-8** encoding, comma separator, header row.
- Each run **appends** new offers; an offer whose `id` is already in the file is not added again.

## Fixed values

### `contract_type`
`CDI`, `CDD`, `SIVP`, `Stage` (includes PFE and summer internships), `Freelance`, `Intérim`,
`Saisonnier`, `Temps partiel`, `Fonction publique`, `Autre`. The scraper maps each site's wording to
these values (e.g. "Contrat à durée indéterminée" → `CDI`, Tanitjobs category "Stage" → `Stage`).

### `governorate`
`Ariana`, `Béja`, `Ben Arous`, `Bizerte`, `Gabès`, `Gafsa`, `Jendouba`, `Kairouan`, `Kasserine`,
`Kébili`, `Le Kef`, `Mahdia`, `La Manouba`, `Médenine`, `Monastir`, `Nabeul`, `Sfax`, `Sidi Bouzid`,
`Siliana`, `Sousse`, `Tataouine`, `Tozeur`, `Tunis`, `Zaghouan`, plus `Étranger` for offers abroad.

## Target classes (`predicted_domain`)
Chosen from the categories of the three sites (Tanitjobs, Keejob, Farojob — ~145 site categories,
survey of 2026-11-29). Approximate share of offers in brackets.

| # | Class | ~share |
|---|---|---|
| 1 | `Informatique & Télécom` (dev, data & IA, réseaux, télécom) | 13 % |
| 2 | `Commercial & Vente` | 13 % |
| 3 | `Industrie, Production & Qualité` | 14 % |
| 4 | `Électricité, Électronique & Mécanique` | 11 % |
| 5 | `Finance, Comptabilité & Banque` | 9 % |
| 6 | `Marketing, Communication & Design` | 6 % |
| 7 | `Administration & Secrétariat` | 6 % |
| 8 | `Service Client & Call Center` | 5 % |
| 9 | `Logistique & Transport` | 4 % |
| 10 | `BTP, Architecture & Immobilier` | 3.5 % |
| 11 | `Santé & Pharmacie` | 3.5 % |
| 12 | `Hôtellerie, Tourisme & Restauration` | 3 % |
| 13 | `Enseignement & Formation` | 2 % |
| 14 | `Ressources Humaines` | 1.5 % |
| 15 | `Autre` (management & conseil, droit, sécurité, agriculture, sport…) | 6 % |

## ML interface
```python
# src/ml/predict.py
MODEL_VERSION: str  # e.g. "tfidf-logreg-v1"; "none" while no model is saved

def predict(title: str, description: str) -> tuple[str, float]: ...
```
- Returns one of the classes above and a confidence in 0–1.
- B owns the low-confidence rule: below a threshold chosen by B, `predict()` returns `Autre`.
  The portal displays whatever `predict()` returns.

## Changelog
- 2026-11-29 — v1 created.
- 2026-11-29 — v1.1 (agreed by Fares & Idriss): `date_posted` nullable + relative dates converted;
  multiple `site_category` values joined with `" | "`; cross-site duplicate rule (DB keeps one, raw CSVs keep all).
- 2026-11-29 — v2 (agreed by Fares & Idriss): 15 classes based on the sites' categories (Data & IA and
  Réseaux & Télécom merged into `Informatique & Télécom`); new columns `governorate`, `experience`,
  `education_level`, `last_seen_at`, `model_version`; fixed values for `contract_type` and `governorate`;
  rules for missing values, stable ids, description text, expired offers, re-classification;
  raw CSV format (UTF-8, append without duplicates); `MODEL_VERSION` + low-confidence rule in the ML interface.
