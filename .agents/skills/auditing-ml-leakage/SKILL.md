---
name: auditing-ml-leakage
description: Audits machine-learning pipelines for data leakage and invalid evaluation — target leakage, train/test contamination, temporal leakage, preprocessing fit on full data, duplicate/near-duplicate rows across splits, and group leakage — and recommends correct splitting and validation. Use when building or reviewing a model, when metrics look suspiciously good, before reporting results, or when changing features or splits. Do not use for pure data-engineering tasks with no model training, or for LLM prompt evals (use driving-tdd-and-evals).
---

# Auditing ML Leakage

## Red flag: metrics too good to be true
Near-perfect AUC/accuracy, large gap between offline and production performance, or a single feature dominating importance → assume leakage until proven otherwise.

## Checklist
1. **Target leakage:** any feature computed from, or only available after, the label? (e.g., `refund_issued` predicting `fraud`, post-outcome timestamps, IDs encoding the label).
2. **Temporal leakage:** for time-dependent problems, split by time; features must use only data available at prediction time (`as_of` joins, no future rows in rolling windows).
3. **Preprocessing leakage:** scalers, imputers, encoders, feature selection, PCA, SMOTE/oversampling fit **only on training folds** — use a `Pipeline` inside CV.
4. **Group leakage:** same user/patient/device/session in train and test → use `GroupKFold` / group-aware splits.
5. **Duplicates:** exact and near-duplicate rows across splits (hash rows; check for augmentations of the same source).
6. **Hyperparameter leakage:** tuning on the test set. Keep a held-out test touched once; tune via CV or a separate validation set.
7. **Label definition drift:** label window overlaps feature window.
8. **Target encoding** done out-of-fold only.

## Procedure
1. Write down the prediction moment: "At time T, with info I, predict Y for entity E."
2. For each feature, state when it becomes available relative to T. Drop or lag anything after T.
3. Re-derive the split strategy from the deployment scenario (random vs time vs group).
4. Re-run evaluation with the corrected pipeline; compare metrics.
5. Sanity checks: shuffled-label baseline (should be ~chance), drop-top-feature ablation, per-slice metrics.

## Report
```
PREDICTION MOMENT: ...
LEAKAGE FOUND: <feature/step> — <why> — <fix>
SPLIT: <strategy and justification>
METRICS: before X → after Y (CV mean ± std, test once)
```
