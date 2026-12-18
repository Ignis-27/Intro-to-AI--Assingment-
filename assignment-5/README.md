# Assignment 5: FastAPI model serving

**Status:** built, tested, and served from Docker (2026-12-18). Only the recording is left. Write-up: [`A5.md`](A5.md); steps: [`STAGE.md`](STAGE.md).

Copied from A4 (per-assignment isolation):
- `app/features.py` ← `../assignment-4/src/features.py`, unchanged; a test checks they are identical.
- `artifacts/metadata.json` and `artifacts/example.json` ← `../assignment-4/artifacts/`.
- `models/model.joblib` ← `../assignment-4/artifacts/model.joblib`. It's git-ignored; copy it on a fresh clone.
- `data/raw/nyc_pluto_24v2_csv.zip` ← `../assignment-4/data/raw/`. It's git-ignored.

## Setup (from `assignment-5/`)
```powershell
python -m venv .venv; .venv\Scripts\python -m pip install -r requirements-dev.txt
```

## 1. Import (ETL)
```powershell
.venv\Scripts\python -m app.etl
```
Bad-record demo (7 of 8 rows rejected; table row count unchanged):
```powershell
.venv\Scripts\python -m app.etl --source tests\fixtures\bad_records.csv
```
Outputs:
- `data/clean/pluto_lots.parquet` and `manifest.json`.
- `data/rejects/pluto_rejects.csv`, which is rewritten each run.

## 2. Serve locally
```powershell
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```
```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/predict -ContentType 'application/json' -Body '{"address": "63-15 Everton Street, Queens, NY 11374", "sale_date": "2025-12-08"}'
```
Interactive docs: http://127.0.0.1:8000/docs

## 3. Tests
```powershell
.venv\Scripts\python -m pytest -q
```

## 4. Docker
Run the full import first (step 1, without `--source`), so `data/clean/` holds the real table.
```powershell
docker build -t a5-predict .
```
```powershell
docker run --rm -p 8000:8000 a5-predict
```
Then call `/predict` exactly as in step 2.
