# Messages for Idriss (Person B) — written by Fares (Person A)

Rules: see "Handoff between A and B" in `CLAUDE.md`.
Open item: `- [ ] **F<n>** YYYY-MM-DD — message`. When done, Idriss changes `[ ]` to `[x]` and adds `→ done YYYY-MM-DD: note`.
Never delete or renumber items.

- [ ] **F1** 2026-11-29 — Data contract v2 (`docs/DATA_CONTRACT.md`): add `MODEL_VERSION = "none"` in `src/ml/predict.py`
  (and set a real name, e.g. `"tfidf-logreg-v1"`, when you save a model). Fares's pipeline writes it to the `model_version` column.
- [ ] **F2** 2026-11-29 — Data contract v2: you own the low-confidence rule. Pick a threshold below which `predict()` returns `Autre`;
  the portal just displays what `predict()` returns.
- [ ] **F3** 2026-11-29 — Data contract v2 has **15 classes** (Data & IA and Réseaux & Télécom merged into `Informatique & Télécom`).
  `src/ml/labels.py` must use exactly those 15 names, accents included.
- [ ] **F4** 2026-11-29 — A first mapping of the ~145 site categories (Tanitjobs, Keejob, Farojob) to the 15 classes, with offer
  counts per category, is in `docs/research/site_categories.md`. Use it as the starting point for `src/ml/labels.py`.
- [ ] **F5** 2026-11-29 — New handoff system (this file + `docs/handoff/to-fares.md`, rules in `CLAUDE.md` → "Handoff between A and B").
  Fares extended your `.claude/hooks/git-sync.sh` so it also lists your open items at startup, including items from
  Fares's pushed `a/*` branches. Sync behaviour is unchanged. Your `CLAUDE.local.md` must contain "Person B" for it to work.
