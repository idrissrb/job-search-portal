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
