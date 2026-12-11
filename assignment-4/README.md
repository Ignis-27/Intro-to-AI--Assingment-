# Assignment 4 — Training pipeline and model comparison

**Status:** Done (2026-12-10). Write-up in [`A4.md`](A4.md); steps in [`STAGE.md`](STAGE.md).

## Setup and run (from `assignment-4/`)
```powershell
python -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt
```
Copy the raw files from `../assignment-3/data/raw/` into `data/raw/`, then:
```powershell
.venv\Scripts\python -m src.build_table
```
```powershell
.venv\Scripts\python -m pytest
```
`build_table` rebuilds `data/processed/labelled.pkl` and writes `results/build_table_counts.json`. It exits 1 if any reference count differs.

## Experiments (step 5)
Each run is one file in `configs/`; its results go to `results/<run>/` (`config.yaml` copy, `metrics.json`, `best_params.json`, `trials.json`).
```powershell
.venv\Scripts\python -m src.train configs\b0_baseline_zip.yaml configs\c1_lr.yaml configs\c2_rf.yaml configs\c3_rf_no_month.yaml configs\c4_lr_no_clip.yaml configs\c5_rf_balanced.yaml
```
```powershell
.venv\Scripts\python -m src.compare
```
`compare` writes `results/summary.md`. Only Jan–Jun is used; Jul–Dec rows are dropped before tuning.

## Holdout and A5 hand-off (step 6, run once)
```powershell
.venv\Scripts\python -m src.evaluate_holdout configs\c3_rf_no_month.yaml
```
Scores Jul–Dec once (a second run is refused; `results/holdout/LOCK.json` records when). It writes `results/holdout/` (metrics, SHAP, PSI) and `artifacts/` (`model.joblib` is git-ignored and rebuilt by this command; `metadata.json` and `example.json` are committed).
