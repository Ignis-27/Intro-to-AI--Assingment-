# Leakage audit before the holdout (2026-12-08)

Run on Jan–Jun only, with C3's tuned settings. No Jul–Dec labels were used.

**Prediction moment:** on a proposed sale date T, given the lot's PLUTO 24v2 record (published May 2024, before every 2025 sale), predict whether the price beats the same-ZIP median of the 12 months before T.

| Check | Evidence | Result |
|---|---|---|
| Target leakage | The features are build year, lot area, assessed value, building area, lat/long (PLUTO May 2024) and the sale date. None use the price, the comparison median or a column published after the sale. `BUILDING/TAX CLASS AT PRESENT` aren't loaded (test). | ✅ None |
| Temporal | Split by month: dev ends 2025-06-30, holdout starts 2025-07-01. Tuning folds always train on earlier months (tests). The label window ends the day before the sale (test). | ✅ |
| Preprocessing | Imputing, clipping, scaling and flags all sit inside one sklearn `Pipeline` per fold. The imputer median comes from the training rows only (test). | ✅ |
| Tuning | Optuna scored on Jan–Jun folds only. Scrambling every Jul–Dec label and feature leaves the CV score unchanged (test). | ✅ |
| Shuffled-label sanity | C3 with shuffled labels gives CV AUC **0.494**, which is chance. | ✅ |
| One feature dominating? | Importance is spread out: lot area 0.27, value per sq ft 0.22, longitude 0.19, latitude 0.18, age 0.13. The best single feature alone gives AUC 0.637. Dropping lot area: 0.710 → 0.645. | ✅ Not suspicious |
| Group / repeat lots | 159 lots sold in both halves (181 holdout rows), and 159 dev/holdout feature rows are identical (the same lots). | ⚠️ Reported: holdout scored with and without them |
| Multi-lot sales | 43 rows share date, price and block with another lot (one deed covering several lots). 84% are labelled 1, against 54% overall. Same date means the same split, so this doesn't leak across the boundary. | ⚠️ Label noise, kept so the reference counts match; noted in A4.md |

**Verdict:** no leakage found. The holdout can be scored once.
