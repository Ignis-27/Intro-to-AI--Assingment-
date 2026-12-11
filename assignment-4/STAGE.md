# Stage A4: Training pipeline and experiments

**Goal:** Implement A3's decisions as a pipeline you can rerun, run config-driven comparisons against the ZIP baseline, score the holdout once, and save the hand-off for A5. Write-up goes in `A4.md` (Part 1 spec, Part 4 results).

Spec (source of truth for the code): [`A4.md`](A4.md) Part 1. A3 decisions: [`../assignment-3/A3.md`](../assignment-3/A3.md). Terms: [`../GLOSSARY.md`](../GLOSSARY.md).

## Inputs
- Brief: https://github.com/bipin-a/aidi-1100-2026/blob/main/Assignments/Assignment4.md
- Raw data: copy `../assignment-3/data/raw/*` into `data/raw/` (git-ignored).
- Handoff: [`../docs/handoff/2026-12-05-a3-wrapup-a4-start.md`](../docs/handoff/2026-12-05-a3-wrapup-a4-start.md)

## Current status (update this when a step finishes)
All steps are **done** (2026-12-10). Next stage: A5, see `../docs/handoff/2026-12-10-a4-wrapup-a5-start.md`.

## Steps (in order)
1. ✅ **Spec:** the user approves `A4.md` Part 1. **No code before this.**
2. ✅ **Setup:** create `.venv` and `requirements.txt` (pandas, numpy, openpyxl, scikit-learn, optuna, shap, pyyaml, joblib, pytest), and copy the raw data.
3. ✅ **Tests first:** the reference counts, the label window, leaky columns absent, single-row features matching table features, folds contain no Jul–Dec rows, preprocessing fit on the training fold only, one change per config, rerun gives the same score.
4. ✅ **Table:** `src/data.py` (copied from A3, source noted), `src/features.py`, and `python -m src.build_table` matching the 4 reference counts.
5. ✅ **Runs:** B0 and C1–C5 from `configs/*.yaml`, with results in `results/<run>/`. Write each run's expected result in A4.md **before** running it.
6. ✅ **Choose, then score the holdout once** (C3 chosen; scored 2026-12-08; audit in `results/leakage_audit.md`): run `auditing-ml-leakage` first. Then `src.evaluate_holdout`: holdout scores with and without repeat lots, SHAP or weights, PSI, and the Part 5 artifacts.
7. ✅ **Part 4 write-up:** results table, comparisons, chosen model, explanation, splits and PSI, changes from A3.
8. ✅ **Recording:** 10 minutes or less, screen, voice and face. Run the pipeline, show the checks passing, walk through the runs, explain the chosen model.

## Rules
- The user makes the decisions. The agent drafts options and checks the work.
- Jul–Dec is touched once, in step 6 only.
- Don't edit `assignment-3/`. Copy from it and note the source.
- Raw data, the processed table and the model stay out of git (`.gitignore` already covers `data/`, `*.joblib`, `models/`, `*.csv`). Save results as JSON or Markdown so they get committed.

## Done when
- `python -m pytest` passes, and `python -m src.build_table` prints the 4 reference counts.
- Every config in `configs/` reruns to the same CV score.
- The Part 5 artifacts load, and `example.json` reproduces exactly.
- A4.md Parts 1 and 4 are complete.
