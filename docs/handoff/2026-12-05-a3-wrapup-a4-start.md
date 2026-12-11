# Handoff: A3 wrap-up → A4 start — 2026-12-05

## Goal
- **A3:** submit (public repo link, `assignment-3/A3.md`, recording of 10 minutes or less).
- **A4:** build a training pipeline that implements A3's decisions exactly, compares the two models against the ZIP baseline, and tunes them with Optuna.

## Current state
- Branch / commit: `main @ 3e9a654` ("assingment 3 done and dusted"). The working tree is clean and matches `origin/main` (github.com/Ignis-27/Intro-to-AI--Assingment-).
- Done (A3):
  - `assignment-3/A3.md` Parts 1–4 and the walk test are written.
  - Walk test runs 1–2 are logged in `assignment-3/walk-test.md`. The fix is the ✅/⏳ status markers in `assignment-3/STAGE.md`.
  - Evidence is in `assignment-3/evidence/`, and the boxes in `assignment-3/README.md` sections 1–2 are ticked.
- Not done (A3): the recording, the "Public GitHub repo link" box in the README, and the submission itself.
- A4: `assignment-4/README.md` only says "Not started". There's no `STAGE.md`, code or venv yet.

## Decisions made (all A3, user-approved; A4 must implement them, see `assignment-3/A3.md` Part 3)
- Label: 1 if the price is above the median of eligible same-ZIP sales in the 12 months before the sale. Skip the sale if it has fewer than 20 comparison sales. There are 7,894 labelled rows, 53.6% of them 1s.
- Models: logistic regression and random forest. Baseline: each ZIP's Jan–Jun rate of 1s.
- Split: train on Jan–Jun 2025 (3,750 rows), test once on Jul–Dec 2025 (4,144 rows). Tune with 5 growing monthly folds (Jan→Feb … Jan–May→Jun). Never use a random split.
- Features: `age_at_sale`, `sale_month`, `log_lotarea`, `assess_per_sqft`, `latitude`, `longitude`, all taken from PLUTO 24v2 and the sale date.
- Never use `BUILDING CLASS AT PRESENT` or `TAX CLASS AT PRESENT`. They are leaky.
- Logistic regression preprocessing: log of lot area, one-hot month, scaling, and clipping of extreme values. Random forest uses the raw numbers.
- Treat 0 values in `yearbuilt` and `bldgarea` as missing. Add a "was missing" flag and fill with the median. Fit every step on training data only.
- No rebalancing. Tuning: Optuna, about 50 trials. Metrics: ROC-AUC (main) and Brier score. Choose the yes/no cut-off on the training months.
- Explaining the models: SHAP for the random forest and the weights for logistic regression. Drift: monthly PSI, with an alert above 0.2.

## Verification status
- Passing: `cd assignment-3; python -m unittest discover -s tests` ran 28 tests, all OK (2026-12-05).
- Not verified: whether the GitHub repo is **public**, and no A4 code exists yet.

## Open questions / blockers
- A4 brief not read yet: https://github.com/bipin-a/aidi-1100-2026/blob/main/Assignments/Assignment4.md (assumed path). Owner: agent, once the user OKs it.
- Repeat sales: 159 lots sold in both halves of the year. Report results with and without them (promised in `A3.md` Part 2). Owner: A4.

## Next steps (ordered, concrete)
1. **A3:** make sure the GitHub repo is public, then tick its box in `assignment-3/README.md`. Record the video and submit.
2. **A4:** read the A4 brief, then write `assignment-4/STAGE.md` and update the A4 row in the `AGENTS.md` table.
3. Create `assignment-4/.venv` and `assignment-4/requirements.txt` (pandas, openpyxl, scikit-learn, optuna, shap, pytest). Don't share them with A3.
4. Copy (don't import) the label and eligibility logic from `assignment-3/checks/data_checks.py` and `feature_checks.py` into `assignment-4/`. Note where each piece came from.
5. Write tests first: the label window, no Jul–Dec rows in training or tuning, preprocessing fit only on training data, the leaky columns missing from the features.
6. Build the pipeline: features → `sklearn.Pipeline` per model → Optuna with the 5 monthly folds → a single holdout evaluation compared with the ZIP baseline.
7. Report ROC-AUC and Brier score, plus results without the repeat-sale lots. Run the `auditing-ml-leakage` skill before reporting.

## Gotchas
- Raw data lives in `assignment-3/data/raw/` and is git-ignored. A4 needs its own copy in `assignment-4/data/raw/`: re-run the download or copy it over.
- Missing counts of 47 and 37 are out of all eligible sales. Counts of 35 and 33 are out of the labelled rows. Both are correct.
- PSI for `sale_month` is left out on purpose, because month is the split axis.
