# Data contract (interface between Person A and Person B)

Change this file only with both teammates' agreement, and add a line to the changelog.

**Stability rule.** Adding a new *nullable* column is cheap and breaks nothing. Renaming or removing a
column, or changing the meaning or format of a value, is expensive — avoid it.

## Table `offers` (SQLite, `data/jobs.db`)

| Column | Type | Filled by | Notes |
|---|---|---|---|
| `id` | TEXT PK | A | `f"{source}:{source_id}"` — see "Stable ids" |
| `source` | TEXT | A | `keejob` / `farojob` / `tanitjobs` |
| `url` | TEXT | A | link to the original offer |
| `title` | TEXT | A | required |
| `company` | TEXT | A | nullable |
| `location` | TEXT | A | raw location text as shown on the site, nullable |
| `governorate` | TEXT | A | one of the fixed values, nullable — see "Fixed values" |
| `contract_type` | TEXT | A | fixed values; several joined with `" \| "` (e.g. `CDD \| SIVP`); nullable |
| `work_mode` | TEXT | A | `Sur site` / `Télétravail` / `Hybride`, nullable |
| `experience` | TEXT | A | fixed values, nullable |
| `education_level` | TEXT | A | fixed values, nullable |
| `salary` | TEXT | A | raw text, nullable |
| `site_category` | TEXT | A | category/sector **as shown on the site** (used by B for weak labels). Several joined with `" \| "` in site order, e.g. `Informatique \| Télécom`. Nullable |
| `description` | TEXT | A | full text, see "Description text"; nullable (detail page unavailable) |
| `date_posted` | DATE TEXT | A | publication date, nullable. Relative dates ("il y a 3 jours") are converted using the scrape date. Empty when the site shows no date — never a guessed or scrape date |
| `date_expires` | DATE TEXT | A | application deadline shown by the site, nullable |
| `scraped_at` | DATETIME TEXT | A | **first** scrape that found the offer; never changes afterwards |
| `last_seen_at` | DATETIME TEXT | A | **latest** scrape that found the offer (updated on every run) |
| `duplicate_of` | TEXT | A | NULL for an original offer; `id` of the original when this row is a cross-site copy |
| `predicted_domain` | TEXT | B (via `predict`) | a class **code**, see "Target classes" |
| `confidence` | REAL | B (via `predict`) | 0–1 |
| `model_version` | TEXT | B (via `MODEL_VERSION`) | which model produced `predicted_domain`; `none` while no model exists |
| `secondary_domain` | TEXT | B (via `predict_top2`) | 2nd most likely class **code**, only when B's model is unsure between two domains; nullable (v3.2) |
| `secondary_confidence` | REAL | B (via `predict_top2`) | 0–1, NULL when `secondary_domain` is NULL (v3.2) |

**Formats.** DATE = `YYYY-MM-DD`. DATETIME = `YYYY-MM-DDTHH:MM:SS`, Tunis local time (`Africa/Tunis`),
no time-zone suffix.

## Rules

### Missing values
A missing value is stored as **NULL** (empty cell in CSV). Never `""`, `"N/A"`, `"-"`, `"Non spécifié"`…
Site placeholders of that kind are converted to NULL by the scraper.

### Stable ids
`source_id` is the **site's own identifier** of the offer (the number in its URL, or for WordPress sites the
post id), never a row counter. The same offer must get the same `id` on every scrape, because B's manual
labels are keyed by `id`.

### Description text
HTML tags are removed, **line breaks are kept**, and the text stays as written (original case, language
and accents). All ML cleaning (lowercasing, stopwords, …) is done by B in `src/ml/preprocess.py`.

### Re-scraping an offer already in the DB
Every site field is updated with the latest values, except `id` and `scraped_at`; `last_seen_at` is set to
now. If `title` or `description` changed, the offer is classified again.

**Quick and full runs.** A *full* run fetches every offer's detail page and updates every field as above.
A *quick* run (every 6 h) fetches the detail page only for offers not yet in the DB; for the others it
updates only the fields shown on the site's list page (title, company, location…) and `last_seen_at`, and
classifies the offer again if its title changed. A full run happens **at least once a day**, so every field
is at most one day old.

### Cross-site duplicates
The same offer can be published on several sites, with a different `id` on each. **Every offer is kept.**
- Two offers are duplicates when they have the same normalized `company`, the same normalized `title`, their
  `date_posted` are **at most 30 days apart** (the same offer is often posted on two sites 1–3 weeks apart), and
  the **same `governorate`** (or one of them NULL): the same ad for two cities is two different jobs.
  Normalized = lowercase, accents removed, punctuation and extra spaces removed (except `+` and `#`: "C++" ≠ "C#");
  for the title, also without the gender mark ("(H/F)", "H/F", "F/H", "(H/F/X)") and, **for Tanitjobs only**
  (or an unknown source), without the trailing " | <place>" it adds (on other sites the part after " | " can be
  a language, e.g. Keejob "Backoffice Specialist | ITALIANO B2").
  If `company` or `date_posted` is NULL, the offer is never treated as a duplicate.
- The offer scraped first is the original (`duplicate_of` NULL); a later offer is a copy of the first
  **original** matching it (an offer is never the copy of a copy).
- The portal shows only originals (and may link to the copies: "also on Keejob").
- If the rule changes, A recomputes `duplicate_of` for the whole table — no data is lost.

### Expired offers
The portal hides an offer when `date_expires` is in the past, or when `last_seen_at` is older than
**7 days**. It stays in the database (still usable for training).

### Re-classification
When a new model is saved, A's pipeline re-runs `predict()` on every row whose `model_version` differs from
the current `MODEL_VERSION`, without scraping again.

## Raw CSV exports (`data/raw/<source>.csv`)
- One file per site: `keejob.csv`, `farojob.csv`, `tanitjobs.csv`.
- **Columns, in this order:** `id, source, url, title, company, location, governorate, contract_type,
  work_mode, experience, education_level, salary, site_category, description, date_posted, date_expires,
  scraped_at`.
- **UTF-8**, comma separator, header row, standard CSV quoting (fields with commas, quotes or line breaks
  are quoted) — readable with `pandas.read_csv(path)`.
- Each run **appends** offers seen for the first time; an `id` already in the file is not added again.
  A row is a snapshot of the offer when first seen; the DB holds the latest version.

## Fixed values

### `contract_type`
`CDI`, `CDD`, `SIVP`, `Stage` (includes PFE and summer internships), `Freelance`, `Intérim`,
`Saisonnier`, `Temps partiel`, `Fonction publique`, `Autre`. The scraper maps each site's wording to
these values (e.g. "Contrat à durée indéterminée" → `CDI`, Tanitjobs category "Stage" → `Stage`).

### `work_mode`
`Sur site`, `Télétravail`, `Hybride`.

### `experience`
`Aucune`, `< 1 an`, `1-2 ans`, `2-5 ans`, `5-10 ans`, `> 10 ans` (scale used by Keejob; Farojob shows no experience).
The scraper maps the site's wording to the bucket containing it (e.g. "3 ans" → `2-5 ans`). A site range that
overlaps two buckets goes to the bucket of its **lower bound** (the minimum experience asked), e.g. Tanitjobs
"1 à 3 ans" → `1-2 ans`, "3 à 5 ans" → `2-5 ans`. NULL if unclear.

### `education_level`
`Primaire`, `Secondaire`, `Formation professionnelle`, `Bac`, `Bac+1`, `Bac+2`, `Bac+3`, `Bac+4`, `Bac+5`,
`Doctorat`. NULL if unclear.

### `governorate`
`Ariana`, `Béja`, `Ben Arous`, `Bizerte`, `Gabès`, `Gafsa`, `Jendouba`, `Kairouan`, `Kasserine`,
`Kébili`, `Le Kef`, `Mahdia`, `La Manouba`, `Médenine`, `Monastir`, `Nabeul`, `Sfax`, `Sidi Bouzid`,
`Siliana`, `Sousse`, `Tataouine`, `Tozeur`, `Tunis`, `Zaghouan`, plus `Étranger` for offers abroad.
NULL when unknown, or when the offer covers several governorates / "toute la Tunisie".

## Target classes (`predicted_domain`)
The DB, the CSVs, the labels and the model use the **code**. Only the portal and the report show the
**display name** — renaming a class only changes its display name. Chosen from the categories of the three
sites (~145 site categories, survey of 2026-11-29, `docs/research/site_categories.md`).

| # | Code | Display name | ~share |
|---|---|---|---|
| 1 | `info_telecom` | Informatique & Télécom (dev, data & IA, réseaux, télécom) | 13 % |
| 2 | `commercial_vente` | Commercial & Vente | 13 % |
| 3 | `industrie_production` | Industrie, Production & Qualité | 14 % |
| 4 | `elec_meca` | Électricité, Électronique & Mécanique | 11 % |
| 5 | `finance_compta` | Finance, Comptabilité & Banque | 9 % |
| 6 | `marketing_comm` | Marketing, Communication & Design | 6 % |
| 7 | `admin_secretariat` | Administration & Secrétariat | 6 % |
| 8 | `service_client` | Service Client & Call Center | 5 % |
| 9 | `logistique_transport` | Logistique & Transport | 4 % |
| 10 | `btp_immobilier` | BTP, Architecture & Immobilier | 3.5 % |
| 11 | `sante_pharma` | Santé & Pharmacie | 3.5 % |
| 12 | `hotellerie_tourisme` | Hôtellerie, Tourisme & Restauration | 3 % |
| 13 | `enseignement_formation` | Enseignement & Formation | 2 % |
| 14 | `rh` | Ressources Humaines | 1.5 % |
| 15 | `autre` | Autre (management & conseil, droit, sécurité, agriculture, sport…) | 6 % |

## ML interface
```python
# src/ml/labels.py
CLASSES: list[str]              # the 15 codes above
DISPLAY_NAMES: dict[str, str]   # code -> display name

# src/ml/predict.py
MODEL_VERSION: str  # e.g. "tfidf-logreg-v1"; "none" while no model is saved

def predict(title: str, description: str | None) -> tuple[str, float]: ...

def predict_top2(title: str, description: str | None) -> tuple[str, float, str | None, float | None]: ...
```
- Returns a class **code** and a confidence in 0–1. Without a model: `("autre", 0.0)`.
- B owns the low-confidence rule: below a threshold chosen by B, `predict()` returns `autre`.
  The portal displays whatever `predict()` returns, via `DISPLAY_NAMES`.
- New optional parameters may be added later (e.g. `site_category=None`) without breaking callers.
- `predict_top2` (v3.2) returns the same main class and confidence as `predict()`, plus a **secondary** class and
  its probability when B's rule says the model is unsure between two domains (threshold chosen by B on the
  hand-checked offers: 2nd probability ≥ 0.25, and main class not `autre` from the low-confidence rule);
  otherwise `(None, None)`. The threshold is part of `MODEL_VERSION`, so changing it re-classifies every offer.
  A's pipeline stores both in `predicted_domain`/`confidence` and `secondary_domain`/`secondary_confidence`;
  the portal shows the secondary domain as a second badge and its domain filter also matches it.

## Changelog
- 2026-11-29 — v1 created.
- 2026-11-29 — v1.1 (agreed by Fares & Idriss): `date_posted` nullable + relative dates converted;
  multiple `site_category` values joined with `" | "`; cross-site duplicate rule (DB keeps one, raw CSVs keep all).
- 2026-11-29 — v2 (agreed by Fares & Idriss): 15 classes based on the sites' categories (Data & IA and
  Réseaux & Télécom merged into `Informatique & Télécom`); new columns `governorate`, `experience`,
  `education_level`, `last_seen_at`, `model_version`; fixed values for `contract_type` and `governorate`;
  rules for missing values, stable ids, description text, expired offers, re-classification;
  raw CSV format (UTF-8, append without duplicates); `MODEL_VERSION` + low-confidence rule in the ML interface.
- 2026-11-29 — v3 (agreed by Fares & Idriss), review to avoid future breaking changes: classes stored as
  stable **codes** + `DISPLAY_NAMES`; duplicates kept and marked with new column `duplicate_of` (replaces
  "DB keeps one"; never a duplicate when company/date is NULL); re-scrape update rule; `experience` and
  `education_level` become fixed values; several `contract_type` values joined with `" | "`; new columns
  `work_mode` and `date_expires`; DATE/DATETIME formats (Tunis time); `description` nullable; exact CSV
  column list and quoting; `governorate` NULL for several governorates.
- 2026-11-29 — v3.1 (proposed by Fares, review by Idriss in the PR): `experience` — a site range overlapping two
  buckets goes to the bucket of its lower bound (Tanitjobs "1 à 3 ans" → `1-2 ans`, was NULL). Scale unchanged.
  Re-scraping: quick runs (detail page only for new offers, list fields for the others) + a full run at least
  once a day.
- 2026-11-30 — v3.2 (proposed by Fares, agreed in principle by Idriss in I12; review in the PR): new nullable
  columns `secondary_domain` + `secondary_confidence` and `predict_top2()` in the ML interface (top 2 contains the
  true class in 93.5 % of hand-checked offers); duplicate rule: title without "(H/F)" and " | <place>", punctuation
  removed, `date_posted` at most 30 days apart instead of equal, same governorate (or NULL). On the DB of
  2026-11-30: 43 → 108 copies, 0 → 15 Keejob/Tanitjobs pairs; without the governorate condition 21 ads for two
  different cities would have been merged.
- 2026-11-30 — v3.2.1 (edge cases found by Idriss in I13, agreed in the PR): duplicate rule keeps `+` and `#`, and
  removes the trailing " | <place>" from Tanitjobs titles only.
