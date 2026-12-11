# Handoff: A4 wrap-up → A5 start — 2026-12-10

## Goal
- **A5:** a FastAPI service that takes `{address, sale_date}` and returns the probability and a yes/no for "sells above the same-ZIP median of the last 12 months". It must build features exactly as A4 does. Response shape: `assignment-3/A3.md` Part 2.

## Current state
- Branch / commit: `main @ 3e9a654`. **Dirty:** all of A4 plus the A3 status ticks are uncommitted. The user is committing them.
- Done (A4, recording included). Everything is in `assignment-4/`:
  - `A4.md`: Part 1 (spec) and Part 4 (results).
  - `STAGE.md` and `README.md`: steps and run commands.
- A3 is submitted. A5: nothing exists yet; there's no `assignment-5/STAGE.md`.

## What A5 receives (A4 Part 5)
- `assignment-4/artifacts/model.joblib`: sklearn `Pipeline` (ColumnTransformer → RandomForest). **Git-ignored** (12 MB).
  - It loads with plain sklearn, without importing `src/`; checked with `python -I`.
  - sha256 `b46c17d0…` is recorded in `metadata.json`.
- `assignment-4/artifacts/metadata.json`: version `c3_rf_no_month@2026-12-08`, trained on 2025-01-02 to 2025-06-30 (3,750 rows), PLUTO `24v2`, 5 features in order, **threshold 0.485019**, sklearn `1.9.1`.
- `assignment-4/artifacts/example.json`: 63-15 Everton St (BBL 4031130053, 11374, 2025-12-08) → prob 0.67, `above_median: true`. Actual: $1.30M against a $985k median (77 comparison sales).
- `assignment-4/src/features.py`: `build_features(pluto_record, sale_date)`. Standard library only, importable on its own.

## Decisions made (all user-approved)
- **Model: C3, random forest without `sale_month`.** CV ROC-AUC 0.710, Brier 0.215. Holdout (Jul–Dec, scored once) 0.741, and 0.753 without repeat lots. Results: `assignment-4/results/`.
- **Model input:** a DataFrame with **all 6** `FEATURES` columns (`sale_month` is ignored), with NaN for missing values. Imputation and missing flags happen inside the pipeline.
- **Yes/no:** `prob >= threshold`, using the threshold from `metadata.json`.
- **Drift:** monthly PSI on the 5 features, alert above 0.2. The baseline numbers are in `assignment-4/results/holdout/psi.json`.

## Verification status
- Passing, from `assignment-4/`:
  - `.venv\Scripts\python -m pytest -q` → **55 passed** (2026-12-10).
  - `python -m src.build_table` → all reference counts OK.
  - `src.compare` works.
  - C1 and C3 reran to identical scores. `evaluate_holdout` refuses a second run.
- Not verified: the C2, C4 and C5 reruns (same seeds, not rerun), and anything about serving.

## Open questions for A5 (owner: user)
- **Address → BBL lookup:** PLUTO `address` matching, or NYC Geoclient? Geoclient needs an API key, which goes in `.env` only, never committed.
- **Should the response include `comparison_median` and `comparison_sales`?** That needs the 2024–25 sales data at serving time, not just PLUTO.
- **Sale dates in 2026+:** PLUTO is frozen at 24v2. Allowed range? Warn, or refuse?

## Next steps
1. Write `assignment-5/STAGE.md` from the A5 brief, then update the A5 row in `AGENTS.md`.
2. Create `assignment-5/.venv` and `requirements.txt`. Pin `scikit-learn==1.9.1` so the model unpickles cleanly. Add fastapi, uvicorn, pydantic, httpx and pytest.
3. **Copy** into `assignment-5/` (per-assignment isolation, note the source):
   - `features.py`
   - `metadata.json`
   - `example.json`
   - `model.joblib`, into `assignment-5/models/` (git-ignored)
4. Write tests first:
   - the `example.json` round-trip (same features, same prob, same yes/no)
   - checking `model.joblib` against the sha256 in `metadata.json`
   - rejecting bad input (unknown address, bad date)
5. Build the API with `building-fastapi-services`.

## Gotchas
- **The model is not in git.** On a fresh clone, rebuild it as follows:
  - Copy the raw data into `assignment-4/data/raw/`, then run `build_table`.
  - Run `evaluate_holdout --force` (the lock exists). This rewrites `results/holdout/`.
- RF predictions repeat bit-for-bit only because the model is saved with `n_jobs=1`. Keep it that way.
- The ZIP baseline scores below 0.5 by design, because the label is relative to the ZIP. It isn't a bug.
- 43 multi-lot rows (one deed spread over several lots) are kept as label noise. See `assignment-4/results/leakage_audit.md`.
