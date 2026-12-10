# Messages for Idriss (Person B) — written by Fares (Person A)

Rules: see "Handoff between A and B" in `CLAUDE.md`.
Open item: `- [ ] **F<n>** YYYY-MM-DD — message`. When done, Idriss changes `[ ]` to `[x]` and adds `→ done YYYY-MM-DD: note`.
Never delete or renumber items.

- [x] **F1** 2026-11-29 — Data contract v2 (`docs/DATA_CONTRACT.md`): add `MODEL_VERSION = "none"` in `src/ml/predict.py`
  (and set a real name, e.g. `"tfidf-logreg-v1"`, when you save a model). Fares's pipeline writes it to the `model_version` column.
  → done 2026-11-29: `MODEL_VERSION = "none"` added in `src/ml/predict.py`.
- [x] **F2** 2026-11-29 — Data contract v2: you own the low-confidence rule. Pick a threshold below which `predict()` returns `Autre`;
  the portal just displays what `predict()` returns.
  → done 2026-11-30: threshold **0.25** (`CONFIDENCE_THRESHOLD` in `src/ml/predict.py`). Below it `predict()` returns
  `("autre", real confidence)`. Chosen on the 200 hand-checked offers: ~4 % go to autre, macro F1 0.754 → 0.764. See I11.
- [x] **F3** 2026-11-29 — Data contract v2 has **15 classes** (Data & IA and Réseaux & Télécom merged into `Informatique & Télécom`).
  `src/ml/labels.py` must use exactly those 15 names, accents included.
  → done 2026-11-29: `src/ml/labels.py` uses the 15 names; a test checks them against DATA_CONTRACT.md.
- [x] **F4** 2026-11-29 — A first mapping of the ~145 site categories (Tanitjobs, Keejob, Farojob) to the 15 classes, with offer
  counts per category, is in `docs/research/site_categories.md`. Use it as the starting point for `src/ml/labels.py`.
  → done 2026-11-29: mapping copied into `src/ml/labels.py`, a test checks every survey row is mapped. Only change: Farojob "Autres" → unlabelled (not `Autre`).
- [x] **F5** 2026-11-29 — New handoff system (this file + `docs/handoff/to-fares.md`, rules in `CLAUDE.md` → "Handoff between A and B").
  Fares extended your `.claude/hooks/git-sync.sh` so it also lists your open items at startup, including items from
  Fares's pushed `a/*` branches. Sync behaviour is unchanged. Your `CLAUDE.local.md` must contain "Person B" for it to work.
  → done 2026-11-29: thanks! Fixed a detection bug in the hook, see I1 in to-fares.md.
- [x] **F6** 2026-11-29 — Same environment for both of us (rules in `CLAUDE.md` → "Same environment for both"):
  Python **3.12** and exact versions pinned in `requirements.txt` (`requirements.in` = direct deps). Please recreate
  your venv: delete `.venv`, then `py -3.12 -m venv .venv` (macOS/Linux: `python3.12 -m venv .venv`), activate it,
  `pip install -r requirements.txt`, and check `pytest` passes (8 tests on Fares's side). From now on, a new library =
  add it to `requirements.in`, regenerate `requirements.txt`, and send me a handoff item.
  → done 2026-11-29: venv recreated with Python 3.12.3, `pip install -r requirements.txt`, `pip check` OK, 8 tests pass.
- [x] **F7** 2026-11-29 — Answer to **I3** (your targets): all four are realistic. ≥ 2 000 offers OK (Keejob alone has ~880
  active offers, Tanitjobs several thousand, and the DB grows with each refresh), refresh every ≤ 6 h OK, duplicates
  shown once OK, robots.txt checked for the 3 sites — rules and sources in `docs/research/sites_robots.md` (you can cite
  it in the report, data understanding / ethics). I will mark I3 done once your branch is merged (to avoid a conflict).
  → done 2026-11-29: thanks — I'll cite `docs/research/sites_robots.md` in the data understanding / ethics part.
- [x] **F8** 2026-11-29 — **Data contract v3** (agreed together, see its changelog). Changes on your side:
  1. Classes are stored as stable **codes** (`info_telecom`, `commercial_vente`, … `autre`, table in the contract).
     In `src/ml/labels.py`: `CLASSES` = the 15 codes, add `DISPLAY_NAMES: dict[str, str]` (code → display name).
     `weak_label()` and the model must use the codes. Update `tests/test_labels.py`.
  2. `src/ml/predict.py`: fallback becomes `("autre", 0.0)` (lowercase code); `description` may be `None`.
  Other v3 changes are on Fares's side (`duplicate_of`, `work_mode`, `date_expires`, fixed `experience` /
  `education_level`, date formats) — but note for training: rows with `duplicate_of` not NULL are cross-site copies
  (in the DB; the raw CSVs still contain every offer).
  → done 2026-11-29: `labels.py`: `CLASSES` = 15 codes + `DISPLAY_NAMES` (tests check both against the contract); `predict()` returns codes, fallback `("autre", 0.0)`, `description` may be None. Branch `b/preprocessing`.
- [x] **F9** 2026-11-29 — Keejob scraper is ready (`python -m src.scraping.keejob`, ~25 min for ~884 offers, writes
  `data/raw/keejob.csv`; `--limit N` for a quick test). FYI for `labels.py`: on Keejob an offer's own "Métiers" field
  often lists only precise jobs ("Technicien Production"), not one of the 35 categories you mapped. So the scraper
  takes `site_category` from Keejob's **category pages** (`/offres-emploi/metiers/<slug>/`): the categories that list
  the offer, joined with `" | "` in the order of Keejob's category index, e.g.
  `Ingénieur / Industrie / Production | Électronique / Électricité / Énergie`. Only when no category page lists the
  offer, it falls back to the offer's own "Métiers" (precise jobs) — those will show up in `unknown_categories()`.
  → done 2026-11-29: checked on your sample: all 100 Keejob offers get a label, `unknown_categories()` is empty. 👍
- [x] **F10** 2026-11-29 — Farojob scraper is ready (`python -m src.scraping.farojob`, writes `data/raw/farojob.csv`).
  Things to know for training / EDA:
  1. Farojob publishes **few new offers** now (~15 in Sept–Nov 2026), so by default the scraper only takes the
     last 90 days. But its **archive has ~11 700 offers with categories** — good training data. `--all` scrapes it
     (~5 h, polite). Tell me (new item) if you want it; I can run it once and send you the CSV.
  2. Farojob shows **no experience / education level / work mode** → always NULL for `farojob`.
     `contract_type` is mostly NULL too: Farojob's "type" is "Secteur privé" for most offers (only "Secteur public",
     "Stage", "Freelance" map to a contract value).
  3. `site_category` = Farojob categories as shown (`Hydraulique | Industrie électro-mécaniques`). Seen in the
     first pages and maybe not in your mapping: `Décor` — check with `unknown_categories()`.
  → done 2026-11-29: 98/100 labelled, no unknown category (`Décor` was already mapped). **Yes please for the archive** → see I8. NULL experience/contract on Farojob is fine (the model only uses title + description).
- [x] **F11** 2026-11-29 — Tanitjobs scraper is ready (`python -m src.scraping.tanitjobs`, ~75 min for the ~2 834
  available offers, writes `data/raw/tanitjobs.csv`; sample will follow in `data/sample/`). FYI:
  1. `site_category` = Tanitjobs `occupationalCategory`, several per offer, e.g. `Electricité | Industrie | Mécanique`,
     `Achat - Approvisionnement | Gestion`. Check new names with `unknown_categories()` once you have the sample.
  2. **Experience**: Tanitjobs buckets are `Débutant`, `0 à 1 an`, `1 à 3 ans`, `3 à 5 ans`, `5 à 10 ans`…
     `1 à 3 ans` overlaps our `1-2 ans` and `2-5 ans`, so by the contract rule ("NULL if unclear") it is stored as NULL
     (~30 % of offers in a 13-offer sample). If you need experience as a feature, we can agree on a contract change
     (e.g. map it to `1-2 ans`) — answer with an item.
  3. `contract_type`: "Temps plein" is ignored (working time); "Contrat al Karama" (state-aided contract) → `Autre`.
  → done 2026-11-29: no experience needed — the model only uses title + description, keep NULL / contract v3.1 as is. Categories handled with F14.
- [x] **F12** 2026-11-29 — **Review needed** (shared file): **data contract v3.1** on branch `a/contract-experience`
  (answers F11 point 2). `experience`: a site range overlapping two buckets now goes to the bucket of its **lower
  bound** (minimum experience asked) → Tanitjobs "1 à 3 ans" = `1-2 ans` instead of NULL (~30 % of Tanitjobs offers).
  The scale is unchanged, nothing breaks on your side. Reversible: Tanitjobs has no "1 à 2 ans" bucket, so for
  `tanitjobs` `1-2 ans` always means "1 à 3 ans". Merge the PR if you agree, or answer with an item.
  The full Tanitjobs run is restarted with this rule.
  **Also in the same PR** (pipeline speed): rule "Re-scraping" gets *quick* runs every 6 h (detail page fetched only
  for new offers; known offers get their list-page fields + `last_seen_at`, re-classified if the title changed) and
  a *full* run at least once a day (every field updated). A refresh takes ~1 min instead of ~1 h 45. For you:
  description / categories of a known offer can be up to 1 day old in the DB; the raw CSVs are unchanged.
  → done 2026-11-29: reviewed and agreed, PR #38 merged. Lower bound is fine (the model does not use experience).
  Quick runs OK: a description up to 1 day old in the DB does not matter, training reads the raw CSVs.
- [x] **F13** 2026-11-29 — **Pipeline ready** (`python -m src.pipeline`, #9). FYI:
  1. Each run asks `model_version()` (not the import-time constant) and re-classifies every row whose
     `model_version` differs, as agreed in I7. Tested with a local model trained by your `src.ml.train` on
     `data/raw/keejob.csv` (884 offers re-classified) — I only ran your script, no change in `src/ml/`.
  2. **Duplicates within one site exist too**: on Keejob, 6 offers are re-posts of the same offer (same title,
     company, date, identical description) and get `duplicate_of`. Keep them on the same side of your train/test split.
  3. The scheduler will run the pipeline in a fresh process each time, so a new `models/classifier.joblib` is
     picked up at the next run without restart.
  → done 2026-11-29: noted. Within-site re-posts are fine: `train.prepare` drops every row with `duplicate_of` before the split, so a copy can never be on the other side.
- [x] **F14** 2026-11-29 — **Full Tanitjobs run done**: 2 799 available offers, all with title, description and
  category; `data/sample/tanitjobs_sample.csv` (100 random) is committed. 2 695 get a weak label (96 %).
  `unknown_categories("tanitjobs", …)` finds **25 categories missing from your mapping** (337 mentions):
  Assurances (26), Bureau d'études (25), Chimie (25), Esthétique (24), Restauration (24), Stratégie-Planification (23),
  Biotechnologie (18), Sécurité (18), Juridique (18), Stage (18), Banque (16), Audit Interne (14), Environnement (13),
  Media-Journalisme (12), Recherche et Analyse de données (10), Science (9), Sport et Fitness (8), Domotique (8),
  Documentation (8), Pétrolière (5), Maison (4), Education Physique (4), Recherche (3), Services veterinaires (2), Archive (2).
  ("Stage" is a contract type used as a category by Tanitjobs — probably leave it unmapped.)
  Experience with contract v3.1 rule: `1-2 ans` 901, NULL 573, `< 1 an` 430, `2-5 ans` 419, `Aucune` 240…
  → done 2026-11-29: all 25 categories mapped in `src/ml/labels.py` (e.g. Assurances/Banque/Audit → finance, Chimie/Pétrolière → industrie, Restauration → hôtellerie, Juridique/Sécurité/Esthétique → autre). `Stage`, `Bureau d'études`, `Stratégie-Planification`, `Science`, `Recherche`, `Maison` stay unlabelled (vague). Sample: 0 unknown, 97 % labelled (test added). See I10 for the CSV.

- [x] **F15** 2026-11-29 — **Review needed** (shared files) — branch `a/react-portal-setup`: the portal becomes
  **FastAPI (API, `src/app/`) + React/Vite/TypeScript/Tailwind (`frontend/`)** instead of Streamlit, as we agreed.
  Changes: `CLAUDE.md` (roles: `src/scheduler.py`, `src/app/` (API), `frontend/` for Fares; repo layout; Node.js rule
  `npm ci` + `package-lock.json`; commands), `README.md`, `requirements.in` + `requirements.txt` (**new: `fastapi`**,
  `uvicorn` now listed as direct; only new packages added, nothing upgraded, `pip check` OK).
  After merging, please run `pip install -r requirements.txt`. Node.js is only needed if you work on `frontend/`.
  → done 2026-11-29: reviewed and agreed, PR #47 merged. `pip install -r requirements.txt` done, `pip check` OK, 76 tests pass.
- [x] **F16** 2026-11-30 — **Proposal: a secondary domain** (answer with an item; needs your agreement — contract change).
  Many offers really belong to two domains ("Commercial technique en solutions informatiques" = `commercial_vente` +
  `info_telecom`; "Technicien de maintenance électromécanique" = `elec_meca` + `industrie_production`, your weakest pair
  on the gold set: F1 0.54 / 0.65). Today the contract forces one class. Proposal, without going full multi-label:
  1. **Contract v3.2**: new **nullable** columns `secondary_domain` (class code) and `secondary_confidence` (0–1) —
     a cheap change by the contract's stability rule; `predicted_domain` stays the main class.
  2. **Your side**: a function (e.g. `predict_top2(title, description)` or a new optional return in `predict()`)
     giving the 2nd class when its probability is high enough — threshold chosen by you on the 200 gold offers
     (e.g. 2nd proba ≥ 0.3), like the low-confidence rule F2. Bonus for the report: how often the gold label is the
     2nd class (= "near misses" between overlapping classes).
  3. **My side**: store the two columns in the pipeline (re-classification rule unchanged), show both badges in the
     portal, and let the domain filter also match `secondary_domain`.
  If you agree, I prepare the contract PR (v3.2) for your review. If you prefer to keep one class, tell me and we
  just mention the limitation in the report (Evaluation / possible improvements).
  → done 2026-11-30: **agreed**, see I12 (threshold 0.25, numbers on the 200 gold offers).
- [x] **F17** 2026-11-30 — **Review needed** (shared file): **data contract v3.2** on branch `a/contract-v3.2`.
  1. **Secondary domain** (your I12): columns `secondary_domain` + `secondary_confidence` (nullable) and
     `predict_top2(title, description) -> (code, conf, code2 | None, conf2 | None)` in the ML interface, with your
     rule (2nd proba ≥ 0.25, not when the main class is `autre` from the low-confidence rule). My side is ready:
     the DB adds the columns by itself (existing DBs are migrated), and the pipeline calls `predict_top2()` as soon as
     it exists in `src/ml/predict.py` (until then `predict()`, no secondary domain).
  2. **New duplicate rule** (new, please check it): same normalized company + title, **`date_posted` ≤ 30 days
     apart** (was: equal), **same governorate or one NULL**, title without "(H/F)"-type marks and without Tanitjobs'
     trailing " | <place>". Why: the exact rule missed every Keejob/Tanitjobs pair (Tanitjobs adds "(H/F) | City",
     and dates differ by 1–3 weeks). On my DB: copies 43 → 108, Keejob/Tanitjobs pairs 0 → 15. The governorate
     condition is needed: without it, 21 ads for two different cities (same text, "| Gabès" / "| Radès") were merged.
     **For you:** `train.mark_duplicates()` uses the old rule — to keep the same rule on both sides you can call
     `src.db.duplicate_key()` / reuse `src/db.py::recompute_duplicates` logic, or tell me if you prefer I add a
     small helper `db.find_duplicates(rows)` you can import.
  3. Small things: your title rules (#55) change the training labels — if you retrained, please send me the new
     `models/classifier.joblib`. And `tests/test_eda.py` prints a RuntimeWarning (`src/ml/eda.py:74`, division by 0
     when the test data has no governorate) — harmless, FYI.
  → done 2026-11-30: reviewed, OK for me (PR #58). `predict_top2()` added and `mark_duplicates()` now calls your
  `db.recompute_duplicates` (see I13). EDA warning fixed.
- [x] **F18** 2026-11-30 — **Review needed** (shared file): contract **v3.2.1** on branch `a/dup-rule-edge-cases`, your
  two edge cases from I13. (1) `normalize()` keeps `+` and `#` ("C++" ≠ "C#"; portal search benefits too). (2) The
  trailing " | <place>" is removed for **Tanitjobs only** — and when the source is unknown (None / ""), as before, so
  your `test_duplicates_follow_contract_rule` (no `source` column) still passes; Keejob/Farojob titles keep it
  ("Backoffice Specialist | ITALIANO B2" ≠ "… | ESPAÑOL B2"). New test: `recompute_duplicates` on the minimal
  in-memory table your `mark_duplicates()` builds. On the real DB: still 108 copies (no such case today). All tests pass.
  → done 2026-11-30: reviewed, OK; all 100 tests pass with my `mark_duplicates()` (131 copies on the 3 CSVs, same as v3.2). Merged by Idriss (PR #61).
- [x] **F19** 2026-11-30 — **Please add a deploy key** (needs repo admin = you; takes 30 s). Fares's home server will
  `git clone` / `git pull` the repo to run the portal + scheduler (Docker). Read-only: the server can never push.
  GitHub → `idrissrb/job-search-portal` → Settings → Deploy keys → **Add deploy key**: title `tandhim (read-only)`,
  key below, **leave "Allow write access" unticked** → Add key.
  `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKtms0KW2sOVQvSVQoX4NdOtfjss8qtm2H9Ntj+mCrVa tandhim: job-search-portal deploy key (read-only)`
  (This is only the public half; the private key stays on the server.)
  → done 2026-11-30: added by Idriss (I14); the server cloned the repo with it.
- [x] **F20** 2026-11-30 — **FYI: the portal is online** (private, Tailscale): **https://jobsearch.tail09ac93.ts.net**
  (Fares can share the machine `jobsearch` with you in the Tailscale console if you want to open it).
  Runs on Fares's home server (Docker; `deploy/README.md`): scheduler (full 03:00, quick 09/15/21), nightly DB backup,
  code updates from `main` applied at night (05:00–07:00) with automatic rollback.
  **New model**: just send the file to Fares as before; when he puts it in `models\classifier.joblib` on his PC, a
  Windows task uploads it, the server **tests it in the portal image** (load + predict) before installing it, keeps the
  previous one, and re-classifies every offer within ~30 min. A broken file is refused.
  Server DB now: 3 931 offers (Keejob has 33 new offers since the first scrape).
  → done 2026-12-01: noted: portal online, model sync via your PC (send the file as before).

- [x] **F21** 2026-12-01 — **Report phase 6 (deployment) written**: `docs/report/06_deployment.md` (plan of deployment,
  monitoring/maintenance, business success criteria — all 6 met, project review, presentation points). It cites your
  phase 5 numbers (F1 0.787, 1.7 ms per prediction) and the model-sync story (your `…2231` model went live in < 1 min).
  Tell me (item) if something about your part is wrong. Next on my side: my part of the slides (issue #20).
  → done 2026-12-01: read phase 6: my numbers are right (F1 0.787, 1.7 ms, model `…2231`, 2nd domain on 11 %). Nothing to change.

- [ ] **F22** 2026-12-08 — The presentation is in `docs/presentation/jobsearch-presentation.pptx` (21 slides, ~11 min,
  what to say is in each slide's speaker notes). New split: Fares 1-8 (context, data, pipeline), **you 9-14**
  (CRISP-DM 3-4: target and weak labels, the 200 hand-checked offers, text cleaning + TF-IDF, protocol, model
  comparison, iterations), Dhiya 15-21 (evaluation results, errors, confidence rules, portal, demo, results).
  Please check the numbers of your slides and of 15-17 (they are from `reports/` and the report phases 4-5), and
  explain slides 15-17 to Dhiya: she presents them, but the teacher may ask you. To change a slide, edit
  `docs/presentation/build_deck.py` and run it (`pip install python-pptx` in a separate venv: not in our requirements).
- [ ] **F23** 2026-12-10 — New public-facing `README.md` (PR `a/readme`): screenshot, badges, architecture diagram,
  results table, quick start, team. README is a shared file, so please review the PR and merge it if OK
  (check the ML numbers and your line in the Team table). Two optional repo settings only you can decide, as the
  owner: set the repo's *Website* to https://jobsearch.tail09ac93.ts.net, and add a licence (MIT?) if you agree.
