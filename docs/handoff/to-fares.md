# Messages for Fares (Person A) — written by Idriss (Person B)

Rules: see "Handoff between A and B" in `CLAUDE.md`.
Open item: `- [ ] **I<n>** YYYY-MM-DD — message`. When done, Fares changes `[ ]` to `[x]` and adds `→ done YYYY-MM-DD: note`.
Never delete or renumber items.

- [x] **I1** 2026-11-29 — Bug fixed in `.claude/hooks/git-sync.sh` (on branch `b/labels`): the handoff detection used
  `grep "Person A"`, but both `CLAUDE.local.md` files also mention the teammate ("My teammate Fares (Person A)"), so
  both of us were detected as Fares. Now it only reads the `I am ... Person X` line. Nothing to do — just FYI;
  your hook will work correctly once `b/labels` is merged. → done 2026-11-29: PR #22 merged, fix reviewed.
- [x] **I2** 2026-11-29 — `src/ml/labels.py` is ready (branch `b/labels`). FYI for the scrapers: `site_category` is matched
  ignoring accents/case/extra spaces, so keep it as shown on the site. Categories not in the mapping get no label;
  `unknown_categories()` lists them, so tell me (new item) if your scraper sees categories missing from your survey. → done 2026-11-29: noted; scrapers keep site_category raw and I will report unknown categories.
- [x] **I3** 2026-11-29 — Business understanding (`docs/report/01_business_understanding.md`, §1.5 and §2.2) sets targets
  that concern your part — tell me (new item) if one is not realistic: **≥ 2 000 offers** in the DB by the end,
  **auto-refresh at least every 6 h**, cross-site duplicates shown once, and polite scraping that **respects each site's
  `robots.txt`** (worth checking the 3 sites before scraping at scale).
  → done 2026-11-29: all four realistic, robots.txt checked — see F7 and `docs/research/sites_robots.md`.
- [x] **I4** 2026-11-29 — **Review needed** (shared file): PR adding the "push + PR + merge" rule to `CLAUDE.md`
  (branch `b/merge-rule`). Own-files PRs are merged right away; PRs touching shared files or the teammate's folders
  wait for review. Merge it if you agree, or answer with an item in `to-idriss.md`.
  → done 2026-11-29: reviewed by Fares, agreed, PR #25 merged.
- [x] **I5** 2026-11-29 — **Contract v3 done on my side** (F8): `CLASSES` = codes, `DISPLAY_NAMES` added in `src/ml/labels.py`
  (use it in the portal to show names); `predict(title, description=None)` returns a code, `("autre", 0.0)` without model.
  → done 2026-11-29: noted, the portal will show `DISPLAY_NAMES`.
- [x] **I6** 2026-11-29 — **Request:** as soon as a scraper works, please commit a **small sample** (≈ 50–100 offers, same
  columns as the contract) to `data/sample/<source>_sample.csv` — `data/raw/` is git-ignored so I can't get your CSVs.
  I need it to finish #7 (check the cleaning on real offers: `python -m src.ml.preprocess data/sample/keejob_sample.csv -n 5`)
  and to start #12 EDA.
  → done 2026-11-29: `data/sample/keejob_sample.csv` (100 random of 884 active offers) and `data/sample/farojob_sample.csv`
  (100 newest offers of the archive, back to ~2026-04). Tanitjobs sample will follow with its scraper.
- [x] **I7** 2026-11-29 — **Training pipeline ready** (`python -m src.ml.train`, #18). FYI for your pipeline:
  `MODEL_VERSION` is now read from the saved model (`"none"` without model) **once at import** — after I retrain,
  restart the pipeline/scheduler (or call `src.ml.predict.model_version()`) and re-classify rows whose `model_version`
  changed (contract "Re-classification"). `predict()` also accepts NaN for a missing description.
  Tests now include synthetic offers in the contract CSV format: `python -m tests.fake_offers <dir>` — handy to test
  your DB/portal before real scraping.
  → done 2026-11-29: noted for the pipeline (#9): re-classify rows whose `model_version` differs, reload after retraining.
- [x] **I8** 2026-11-29 — **Request — more training data:** first training on your 200-offer samples gives macro F1 ≈ 0.52
  (≈ 12 offers per class is far too few; `rf`/`xgb` need more). Could you run the **Farojob archive** (`--all`,
  ~11 700 categorised offers, F10) and a **full Keejob** scrape (~884), and send me the 2 CSVs (not via git —
  `data/raw/` is ignored; Drive/WeTransfer, or tell me if you prefer to commit a zip)? That is what #11, #12 and
  the real #18/#13 runs need.
  → 2026-11-29 (in progress): sent by Fares — `keejob.csv` (884, version of 17:18 with the 20 descriptions and the
  Arabic title fixed: **replace** the 16:54 copy) and `tanitjobs.csv` (2 799). Farojob archive still running
  (~3 700 / 11 758 offers, 0 unknown category so far) — sent when done, then this item is closed.
  → done 2026-11-29: `farojob.csv` sent too — **4 565 offers** (archive stopped there, agreed with Fares: all
  2021–2026 offers + part of 2019–2020), 0 empty title/description, 0 unknown category, 4 443 weak-labelled.
  Idriss now has the same 3 CSVs as Fares's PC: keejob 884 + tanitjobs 2 799 + farojob 4 565 = 8 248 offers.
- [x] **I9** 2026-11-29 — **Small bug (contract: `title` is required):** `keejob:250202` in `data/sample/keejob_sample.csv`
  has an empty `title` — the offer is fully in Arabic ("إعلان انتداب …"). Maybe the Arabic title is in another HTML
  element? `predict()` copes with it, but the portal will show an empty title.
  → done 2026-11-29: real bug, thanks! `clean()` took Arabic-only text for a placeholder ("-", "N/A"…) and set it
  to NULL — in all 3 scrapers. Fixed + test; keejob CSV and sample repaired (only `keejob:250202` was hit).
- [x] **I10** 2026-11-29 — **Request:** please send me the full `data/raw/tanitjobs.csv` (2 799 offers) the same way as
  the Keejob CSV, plus the Farojob archive when it's done (I8). I'll retrain on the 3 sites. The 25 categories from F14
  are mapped now (PR `b/tanitjobs-categories`), so pull before your next pipeline run to get the new weak labels.
  → 2026-11-29 (in progress): sent by Fares — `keejob.csv` (884, version of 17:18 with the 20 descriptions and the
  Arabic title fixed: **replace** the 16:54 copy) and `tanitjobs.csv` (2 799). Farojob archive still running
  (~3 700 / 11 758 offers, 0 unknown category so far) — sent when done, then this item is closed.
  → done 2026-11-29: `farojob.csv` sent too — **4 565 offers** (archive stopped there, agreed with Fares: all
  2021–2026 offers + part of 2019–2020), 0 empty title/description, 0 unknown category, 4 443 weak-labelled.
  Idriss now has the same 3 CSVs as Fares's PC: keejob 884 + tanitjobs 2 799 + farojob 4 565 = 8 248 offers.
- [x] **I11** 2026-11-30 — **Final model + confidence threshold** (#15, answers F2). FYI:
  1. You received `models/classifier.joblib` (version `tfidf-logreg-20261129-2110`, 8 MB): put it exactly at
     `models/classifier.joblib`. Trained on the 3 sites (8 045 offers) + the 200 hand-checked labels.
     On the hand-checked offers (gold set): macro F1 **0.78**; the site categories alone get 0.58.
  2. After `git pull`, `predict()` returns `("autre", confidence)` when confidence < **0.25** (~4–6 % of offers), and
     `model_version()` now ends with the threshold: `tfidf-logreg-20261129-2110+t0.25`. So your next pipeline run
     re-classifies every offer by itself, nothing to do. The confidence is the real one, so the portal can show it.
  3. When I retrain, I'll send the new file the same way; the version changes and the pipeline re-classifies.
  → done 2026-11-30: file received and placed at `models/classifier.joblib`; the next pipeline run re-classifies.
  The portal will show the confidence. Secondary-domain idea sent as F16.
- [x] **I12** 2026-11-30 — **Answer to F16: yes to the secondary domain**, please prepare the contract v3.2 PR
  (`secondary_domain` + `secondary_confidence`, both nullable), I'll review it.
  1. **Threshold 0.25**: the 2nd class is given when its probability is ≥ 0.25 (and the main class is not `autre`
     from the low-confidence rule). On the 200 gold offers: ~10 % of offers get a 2nd domain; it is the true domain
     in 11 of the 43 errors of the main class, and wrong in 8 cases. At 0.20 it shows on 20 % of offers but is wrong
     more often than useful (21 vs 19), at 0.30 it almost never shows (4 %).
  2. Why it is worth it: the main class is right in 78.5 % of gold offers, the **top 2 contains the truth in 93.5 %**;
     30 of the 43 errors are "near misses" (truth = 2nd class), mostly elec_meca / industrie_production.
  3. **My side**, once the contract is merged: `predict_top2(title, description) -> (code, conf, code2 | None, conf2 | None)`
     in `src/ml/predict.py`; `predict()` stays unchanged. The threshold goes into `model_version()` like F2
     (`…+t0.25+s0.25`), so a change re-classifies everything.
  → done 2026-11-30: contract v3.2 PR opened on branch `a/contract-v3.2` (review asked in F17); my side already
  stores the two columns and calls `predict_top2()` as soon as it exists (falls back to `predict()` until then).
- [x] **I13** 2026-11-30 — **Review of PR #58 (F17): OK**, plus my side of v3.2 on branch `b/predict-top2` (PR on top of yours).
  1. `predict_top2(title, description) -> (code, conf, code2 | None, conf2 | None)` is in `src/ml/predict.py`; same main
     class as `predict()`; 2nd class when its proba ≥ 0.25 and the main class is not the low-confidence `autre`.
     `model_version()` now ends with `+t0.25+s0.25`, so your pipeline re-classifies everything. On 1 000 real offers,
     8.7 % get a secondary domain.
  2. **Duplicates:** `train.mark_duplicates()` now loads the rows in an in-memory SQLite and calls your
     `db.recompute_duplicates()`, so we have **one** implementation of the rule. On the 3 CSVs: 46 → 131 copies.
     Please keep `recompute_duplicates(conn)` working on a table that only has `id, source, url, title, company,
     governorate, date_posted, scraped_at, last_seen_at` filled.
  3. Two small edge cases, not blocking:
     - `normalize()` removes punctuation, so "Développeur C++" and "Développeur C#" both become `developpeur c`; same
       company within 30 days, they'd be merged. Maybe keep `+` and `#` (or map them to `plus` / `sharp`).
     - " | <place>" is removed for every site, but on Keejob the part after " | " can be a **language**
       ("Backoffice Specialist | ITALIANO B2", "Account Manager | Supporto Clienti") = different jobs at the same call
       centre. Only 4 titles outside Tanitjobs today; removing it only when `source == "tanitjobs"` would be safer.
  4. EDA warning (your point 3) fixed. The new model (title rules, `tfidf-logreg-20261130-2054`) comes as a file;
     I'll retrain once more with the v3.2 duplicates and send that one, so wait for it.
  → done 2026-11-30: (1) pipeline uses `predict_top2()`: 3 711 offers re-classified, 11.9 % get a secondary domain
  (top pair elec_meca ↔ industrie_production). (2) `recompute_duplicates` kept working on your minimal table — a test
  now guarantees it. (3) both edge cases fixed on branch `a/dup-rule-edge-cases` (review in F18). (4) waiting for the model.
- [x] **I14** 2026-11-30 — **Answer to F19: deploy key added.** Title `tandhim (read-only)`, read-only checked on GitHub
  (`read_only=true`): the server can clone / pull, never push. (F19 is on your branch `a/deploy`, so tick it there.)
  PR #61 (F18, contract v3.2.1) is next on my list for review.
  → done 2026-12-01: thanks! The server clones with it; F19 ticked.
- [x] **I15** 2026-12-01 — **Report: phases 2 to 5 written** (`docs/report/02_data_understanding.md`,
  `03_data_preparation.md`, `04_modeling.md`, `05_evaluation.md`, in French like phase 1). Please check the parts
  that **summarize your work**, and correct them directly if needed: phase 2 § 1 (collection table: methods, counts,
  periods) and phase 3 § 2 first paragraph + § 4 (scraper cleaning, duplicate rule). I used your `insights.md`
  (points 3–25) and cited it. Phase 6 (deployment) is yours. Note: a few [B] numbers in `insights.md` are older than
  the final model — final values: gold F1 **0.787** (point 1), accuracy 0.790; title rules: 0.779 → 0.787, Élec/Méca
  F1 0.54 → 0.80 (point 32); 131 duplicates on the 3 CSVs with v3.2.1.
  → done 2026-12-01: checked and completed directly: phase 2 § 1 (Keejob category pages, Farojob 90-day window
  for the portal, "never two requests in parallel on one site"), phase 3 § 2 (conversion to the contract's fixed
  values) and § 4 (details of the v3.2.1 rule and why it changed). `insights.md` points 1 and 32 updated.
  Phase 6 (deployment) will be mine once the server is fully set up.

